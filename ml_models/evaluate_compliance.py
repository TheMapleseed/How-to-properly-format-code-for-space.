#!/usr/bin/env python3
"""
NASA C Code Compliance Evaluation Script

Evaluates C code using the shared deterministic checker (tools.compliance_checker)
and optional trusted ML models.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import pandas as pd
import torch
from rich.console import Console
from rich.table import Table
from transformers import AutoTokenizer

# Shared checker is the source of truth for Power of 10 / style rules.
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from tools.compliance_checker import NASAComplianceChecker  # noqa: E402

from compliance_model import ComplianceClassifier  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
console = Console()


def _safe_torch_load(path: Path, map_location):
    """Load a state dict without arbitrary pickle side effects when possible."""
    try:
        return torch.load(path, map_location=map_location, weights_only=True)
    except TypeError:
        # Older torch: refuse by default unless explicitly allowed elsewhere.
        logger.error(
            "Refusing torch.load without weights_only support. "
            "Upgrade PyTorch >= 2.0 or export weights-only checkpoints."
        )
        raise
    except Exception:
        # weights_only can fail on older checkpoint formats that wrap full modules.
        logger.warning(
            "weights_only load failed for %s; falling back to full load. "
            "Only do this for models you built and trust.",
            path,
        )
        return torch.load(path, map_location=map_location)


class ComplianceEvaluator:
    """Evaluates C code for NASA compliance using checker + optional models."""

    def __init__(self, models_dir: str, *, allow_untrusted_models: bool = False):
        self.models_dir = Path(models_dir)
        self.allow_untrusted_models = allow_untrusted_models
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.rf_model = None
        self.nn_model = None
        self.tokenizer = None
        self.checker = NASAComplianceChecker()
        self._load_models()

    def _load_models(self) -> None:
        rf_path = self.models_dir / "random_forest_model.joblib"
        if rf_path.exists():
            if not self.allow_untrusted_models:
                logger.warning(
                    "Skipping joblib model at %s (pickle can execute code). "
                    "Pass allow_untrusted_models=True only for trusted local artifacts.",
                    rf_path,
                )
            else:
                self.rf_model = joblib.load(rf_path)
                logger.info("Random Forest model loaded")

        nn_path = self.models_dir / "neural_network_model.pt"
        if nn_path.exists():
            try:
                self.nn_model = ComplianceClassifier("microsoft/codebert-base")
                state = _safe_torch_load(nn_path, map_location=self.device)
                self.nn_model.load_state_dict(state)
                self.nn_model.to(self.device)
                self.nn_model.eval()
                self.tokenizer = AutoTokenizer.from_pretrained("microsoft/codebert-base")
                logger.info("Neural Network model loaded")
            except Exception as exc:
                logger.error("Failed to load neural model: %s", exc)
                self.nn_model = None
                self.tokenizer = None

    def extract_features(self, code: str) -> Dict[str, Any]:
        """Extract simple structural features for optional RF models."""
        lines = code.split("\n")
        return {
            "code_length": len(code),
            "function_count": code.count("{"),  # coarse; RF features are auxiliary
            "line_count": len(lines),
            "complexity_score": sum(code.count(k) for k in ("if", "while", "for", "case", "&&", "||")) + 1,
            "nesting_depth": self._nesting_depth(code),
            "variable_count": code.count("int ") + code.count("uint"),
            "pointer_count": code.count("*"),
            "loop_count": code.count("for") + code.count("while"),
            "conditional_count": code.count("if") + code.count("switch"),
            "violation_count": 0,
        }

    @staticmethod
    def _nesting_depth(code: str) -> int:
        depth = 0
        max_depth = 0
        for ch in code:
            if ch == "{":
                depth += 1
                max_depth = max(max_depth, depth)
            elif ch == "}":
                depth = max(0, depth - 1)
        return max_depth

    def check_power_of_10_rules(self, code: str) -> List[Dict[str, Any]]:
        """Delegate to the shared deterministic checker."""
        self.checker.load_code(code)
        violations = self.checker.check_all_rules()
        return [v.to_dict() for v in violations]

    def predict_compliance(self, code: str) -> Dict[str, Any]:
        """Predict compliance using checker first, ML second."""
        features = self.extract_features(code)
        self.checker.load_code(code)
        violations = self.checker.check_all_rules()
        features["violation_count"] = len(violations)

        compliance_score = self.checker.calculate_compliance_score()
        compliance_level = self.checker.get_compliance_level()

        ml_score: Optional[float] = None
        ml_level: Optional[int] = None

        if self.rf_model is not None:
            feature_df = pd.DataFrame([features])
            x = feature_df.drop(columns=["violation_count"])
            ml_score = float(self.rf_model.predict(x)[0])

        if self.nn_model is not None and self.tokenizer is not None:
            try:
                encoding = self.tokenizer(
                    code,
                    truncation=True,
                    padding="max_length",
                    max_length=512,
                    return_tensors="pt",
                )
                with torch.no_grad():
                    input_ids = encoding["input_ids"].to(self.device)
                    attention_mask = encoding["attention_mask"].to(self.device)
                    classification_logits, regression_score = self.nn_model(
                        input_ids, attention_mask
                    )
                    ml_level = int(torch.argmax(classification_logits, dim=1).item())
                    ml_score = float(regression_score.item() * 100.0)
            except Exception as exc:
                logger.warning("Neural network prediction failed: %s", exc)

        return {
            "compliance_score": compliance_score,
            "compliance_level": compliance_level,
            "violations": [v.to_dict() for v in violations],
            "features": features,
            "ml_score": ml_score,
            "ml_level": ml_level,
            "checker": "tools.compliance_checker.NASAComplianceChecker",
        }

    def generate_report(self, code: str, result: Dict[str, Any]) -> str:
        """Generate a detailed compliance report."""
        # Reuse checker text report for consistency when possible
        self.checker.load_code(code)
        self.checker.check_all_rules()
        base = self.checker.generate_report()
        extras: List[str] = []
        if result.get("ml_score") is not None:
            extras.append(f"ML Model Score: {result['ml_score']:.1f}/100")
        if result.get("ml_level") is not None:
            level_names = [
                "Fully Compliant",
                "Minor Issues",
                "Moderate Issues",
                "Major Issues",
                "Non-Compliant",
            ]
            idx = result["ml_level"]
            if 0 <= idx < len(level_names):
                extras.append(f"ML Model Level: {level_names[idx]}")
        if extras:
            return base + "\n" + "\n".join(extras) + "\n"
        return base


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate C code for NASA compliance")
    parser.add_argument("--code-file", help="Path to C code file")
    parser.add_argument("--code-string", help="C code as string")
    parser.add_argument(
        "--models-dir",
        default="./trained_models",
        help="Directory containing trained models",
    )
    parser.add_argument("--output-file", help="Output file for report")
    parser.add_argument(
        "--allow-untrusted-models",
        action="store_true",
        help="Allow loading pickle/joblib models (trusted artifacts only)",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text")
    args = parser.parse_args()

    if not args.code_file and not args.code_string:
        console.print("[red]Error: Must provide either --code-file or --code-string[/red]")
        sys.exit(1)

    if args.code_file:
        code_path = Path(args.code_file).expanduser().resolve()
        if not code_path.is_file():
            console.print(f"[red]File not found: {code_path}[/red]")
            sys.exit(1)
        code = code_path.read_text(encoding="utf-8", errors="replace")
    else:
        code = args.code_string

    evaluator = ComplianceEvaluator(
        args.models_dir,
        allow_untrusted_models=args.allow_untrusted_models,
    )
    result = evaluator.predict_compliance(code)

    if args.json:
        payload = json.dumps(result, indent=2)
        if args.output_file:
            Path(args.output_file).write_text(payload + "\n", encoding="utf-8")
        else:
            print(payload)
        return

    report = evaluator.generate_report(code, result)
    if args.output_file:
        Path(args.output_file).write_text(report + "\n", encoding="utf-8")
        console.print(f"[green]Report saved to {args.output_file}[/green]")
    else:
        console.print(report)

    table = Table(title="Compliance Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")
    table.add_row("Compliance Score", f"{result['compliance_score']}/100")
    table.add_row("Compliance Level", result["compliance_level"].replace("_", " ").title())
    table.add_row("Violations", str(len(result["violations"])))
    table.add_row("Checker", "NASAComplianceChecker")
    console.print(table)


if __name__ == "__main__":
    main()
