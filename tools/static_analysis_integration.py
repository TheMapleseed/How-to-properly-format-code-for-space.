#!/usr/bin/env python3
"""
Static Analysis Integration for NASA C Code Compliance

Runs available third-party analyzers and maps findings to Power of 10 /
NASA C rule categories. Parsing is strict (XML/CSV/structured text); missing
tools produce empty results, not fabricated findings.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Hard limits so runaway tools cannot hang NASA tooling pipelines.
_TOOL_TIMEOUT_SEC = 60
_VERSION_TIMEOUT_SEC = 5
_REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class StaticAnalysisResult:
    """Result from a static analysis tool."""

    tool_name: str
    file_path: str
    line_number: int
    severity: str
    message: str
    rule_id: str
    category: str
    confidence: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _tool_available(binary: str) -> bool:
    if shutil.which(binary) is None:
        return False
    try:
        result = subprocess.run(
            [binary, "--version"],
            capture_output=True,
            text=True,
            timeout=_VERSION_TIMEOUT_SEC,
            check=False,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def _run(cmd: List[str], timeout: int = _TOOL_TIMEOUT_SEC) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


class StaticAnalysisIntegrator:
    """Integrates multiple static analysis tools for compliance checking."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}
        self.available = {
            "cobra": self._cobra_available(),
            "cppcheck": _tool_available("cppcheck"),
            "clang_tidy": _tool_available("clang-tidy"),
            "splint": _tool_available("splint"),
            "flawfinder": _tool_available("flawfinder"),
        }
        logger.info(
            "Available static analysis tools: %s",
            [name for name, ok in self.available.items() if ok] or ["(none)"],
        )

    @staticmethod
    def _cobra_available() -> bool:
        try:
            from tools.cobra_check import _resolve_cobra  # local import

            _resolve_cobra()
            return (_REPO_ROOT / "third_party" / "cobra" / "rules").is_dir()
        except Exception:
            # Allow running as script from tools/ without package install.
            bin_path = _REPO_ROOT / "third_party" / "cobra_bin" / "cobra"
            src_path = _REPO_ROOT / "third_party" / "cobra" / "src" / "cobra"
            return bin_path.is_file() or src_path.is_file()

    def run_cobra(self, file_path: str, ruleset: str = "p10") -> List[StaticAnalysisResult]:
        """Run NASA/JPL-origin Cobra with Power of 10 or JPL rules."""
        if not self.available["cobra"]:
            logger.warning("cobra not available (run tools/setup_cobra.sh)")
            return []
        sys_path_added = False
        if str(_REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(_REPO_ROOT))
            sys_path_added = True
        try:
            from tools.cobra_check import run_cobra
        except ImportError:
            logger.error("tools.cobra_check import failed")
            return []
        finally:
            # Keep path for subsequent imports; no need to remove.
            _ = sys_path_added

        try:
            proc = run_cobra([Path(file_path)], ruleset=ruleset, timeout=_TOOL_TIMEOUT_SEC)
        except Exception as exc:
            logger.error("cobra error for %s: %s", file_path, exc)
            return []

        results: List[StaticAnalysisResult] = []
        detail_name = "_P10_.txt" if ruleset.startswith("p10") else "_JPL_.txt"
        if ruleset == "jpl":
            detail_name = "_JPL_.txt"
        detail = Path.cwd() / detail_name
        if not detail.is_file():
            # Fall back to parsing stdout captions when detail file absent.
            for line in (proc.stdout or "").splitlines():
                if "Rule" in line or "patterns" in line:
                    results.append(
                        StaticAnalysisResult(
                            tool_name="cobra",
                            file_path=file_path,
                            line_number=0,
                            severity="warning",
                            message=line.strip(),
                            rule_id=ruleset,
                            category=f"cobra_{ruleset}",
                            confidence=0.95,
                        )
                    )
            return results

        current_rule = ruleset
        for line in detail.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("=== "):
                current_rule = line.strip("= ").strip()
                continue
            # Lines like: "     9    goto done;"
            m = re.match(r"^\s*(\d+)\s+(.*\S)\s*$", line)
            if not m:
                continue
            # Skip range headers like "2: 2..5 (3 lines)"
            if re.match(r"^\d+:\s*\d+", line.strip()):
                continue
            results.append(
                StaticAnalysisResult(
                    tool_name="cobra",
                    file_path=file_path,
                    line_number=int(m.group(1)),
                    severity="warning",
                    message=m.group(2),
                    rule_id=current_rule,
                    category=f"cobra_{ruleset}",
                    confidence=0.95,
                )
            )
        return results

    def run_cppcheck(self, file_path: str) -> List[StaticAnalysisResult]:
        if not self.available["cppcheck"]:
            logger.warning("cppcheck not available")
            return []
        cmd = [
            "cppcheck",
            "--enable=warning,style,performance,portability",
            "--xml",
            "--xml-version=2",
            "--suppress=missingIncludeSystem",
            "--suppress=unusedFunction",
            file_path,
        ]
        try:
            proc = _run(cmd)
        except subprocess.TimeoutExpired:
            logger.error("cppcheck timed out for %s", file_path)
            return []
        except OSError as exc:
            logger.error("cppcheck error for %s: %s", file_path, exc)
            return []
        # cppcheck writes XML to stderr by design.
        xml_blob = proc.stderr if proc.stderr.strip().startswith("<?xml") else proc.stdout
        if not xml_blob.strip():
            xml_blob = proc.stderr or proc.stdout
        return self._parse_cppcheck_xml(xml_blob, file_path)

    def run_clang_tidy(self, file_path: str) -> List[StaticAnalysisResult]:
        if not self.available["clang_tidy"]:
            logger.warning("clang-tidy not available")
            return []
        # Prefer export-fixes YAML/JSON-ish diagnostics over console text.
        # clang-tidy text diagnostics are still parsed as a reliable fallback.
        cmd = [
            "clang-tidy",
            file_path,
            "--quiet",
            "--checks=-*,bugprone-*,clang-analyzer-*,cert-*,misc-redundant-expression",
            "--",
            "-std=c11",
        ]
        try:
            proc = _run(cmd)
        except subprocess.TimeoutExpired:
            logger.error("clang-tidy timed out for %s", file_path)
            return []
        except OSError as exc:
            logger.error("clang-tidy error for %s: %s", file_path, exc)
            return []
        return self._parse_clang_tidy_text(proc.stdout + "\n" + proc.stderr, file_path)

    def run_splint(self, file_path: str) -> List[StaticAnalysisResult]:
        if not self.available["splint"]:
            logger.warning("splint not available")
            return []
        cmd = [
            "splint",
            "+bounds",
            "+strict",
            "-showsummary",
            "-expect",
            "9999",
            file_path,
        ]
        try:
            proc = _run(cmd)
        except subprocess.TimeoutExpired:
            logger.error("splint timed out for %s", file_path)
            return []
        except OSError as exc:
            logger.error("splint error for %s: %s", file_path, exc)
            return []
        return self._parse_splint_output(proc.stdout + "\n" + proc.stderr, file_path)

    def run_flawfinder(self, file_path: str) -> List[StaticAnalysisResult]:
        if not self.available["flawfinder"]:
            logger.warning("flawfinder not available")
            return []
        # CSV is stable and machine-parseable; avoid HTML scraping.
        cmd = [
            "flawfinder",
            "--csv",
            "--columns",
            "--dataonly",
            "--minlevel=1",
            file_path,
        ]
        try:
            proc = _run(cmd)
        except subprocess.TimeoutExpired:
            logger.error("flawfinder timed out for %s", file_path)
            return []
        except OSError as exc:
            logger.error("flawfinder error for %s: %s", file_path, exc)
            return []
        return self._parse_flawfinder_csv(proc.stdout, file_path)

    def _parse_cppcheck_xml(self, xml_output: str, file_path: str) -> List[StaticAnalysisResult]:
        results: List[StaticAnalysisResult] = []
        if not xml_output or not xml_output.strip():
            return results
        try:
            root = ET.fromstring(xml_output)
        except ET.ParseError as exc:
            logger.warning("Failed to parse cppcheck XML for %s: %s", file_path, exc)
            return results

        # Prefer <errors><error>…; fall back to any <error> nodes.
        error_nodes = root.findall(".//error")
        for err in error_nodes:
            rule_id = err.get("id") or "cppcheck"
            severity = err.get("severity") or "warning"
            message = err.get("msg") or err.get("verbose") or ""
            line_number = 0
            loc = err.find("location")
            if loc is not None:
                try:
                    line_number = int(loc.get("line") or "0")
                except ValueError:
                    line_number = 0
            results.append(
                StaticAnalysisResult(
                    tool_name="cppcheck",
                    file_path=file_path,
                    line_number=line_number,
                    severity=severity,
                    message=message,
                    rule_id=rule_id,
                    category=self._map_cppcheck_to_nasa(rule_id),
                    confidence=0.9,
                )
            )
        return results

    def _parse_clang_tidy_text(self, text: str, file_path: str) -> List[StaticAnalysisResult]:
        """Parse clang-tidy diagnostic lines: path:line:col: severity: message [check]."""
        results: List[StaticAnalysisResult] = []
        pattern = re.compile(
            r"^(?P<path>[^:\n]+):(?P<line>\d+):(?P<col>\d+):\s*"
            r"(?P<severity>error|warning|note):\s*"
            r"(?P<message>.*?)\s*"
            r"\[(?P<check>[^\]]+)\]\s*$",
            re.MULTILINE,
        )
        for match in pattern.finditer(text or ""):
            if match.group("severity") == "note":
                continue
            check = match.group("check")
            try:
                line_number = int(match.group("line"))
            except ValueError:
                line_number = 0
            results.append(
                StaticAnalysisResult(
                    tool_name="clang-tidy",
                    file_path=file_path,
                    line_number=line_number,
                    severity=match.group("severity"),
                    message=match.group("message").strip(),
                    rule_id=check,
                    category=self._map_clang_tidy_to_nasa(check),
                    confidence=0.85,
                )
            )
        return results

    def _parse_splint_output(self, text_output: str, file_path: str) -> List[StaticAnalysisResult]:
        results: List[StaticAnalysisResult] = []
        # Typical: file:line:col: message  OR  file:line: message
        line_pattern = re.compile(
            r"^(?P<path>[^:\n]+):(?P<line>\d+)(?::(?P<col>\d+))?:\s*(?P<message>.+)$",
            re.MULTILINE,
        )
        for match in line_pattern.finditer(text_output or ""):
            message = match.group("message").strip()
            if not message or message.lower().startswith("parse error"):
                # Still record parse errors — they indicate the tool could not analyze.
                pass
            try:
                line_number = int(match.group("line"))
            except ValueError:
                line_number = 0
            results.append(
                StaticAnalysisResult(
                    tool_name="splint",
                    file_path=file_path,
                    line_number=line_number,
                    severity="warning",
                    message=message,
                    rule_id="splint",
                    category=self._map_splint_to_nasa(message),
                    confidence=0.8,
                )
            )
        return results

    def _parse_flawfinder_csv(self, csv_output: str, file_path: str) -> List[StaticAnalysisResult]:
        results: List[StaticAnalysisResult] = []
        if not csv_output or not csv_output.strip():
            return results
        reader = csv.DictReader(io.StringIO(csv_output))
        for row in reader:
            # Expected columns vary slightly by version; be defensive.
            try:
                line_number = int(row.get("Line") or row.get("line") or "0")
            except ValueError:
                line_number = 0
            try:
                level = int(row.get("Level") or row.get("level") or "1")
            except ValueError:
                level = 1
            message = (
                row.get("Warning")
                or row.get("warning")
                or row.get("Name")
                or row.get("name")
                or ""
            ).strip()
            rule = (row.get("Name") or row.get("name") or "flawfinder").strip()
            results.append(
                StaticAnalysisResult(
                    tool_name="flawfinder",
                    file_path=file_path,
                    line_number=line_number,
                    severity=f"risk_level_{level}",
                    message=message,
                    rule_id=rule,
                    category=self._map_flawfinder_to_nasa(message),
                    confidence=0.75,
                )
            )
        return results

    def _map_cppcheck_to_nasa(self, rule_id: str) -> str:
        mapping = {
            "unusedFunction": "style_unused_code",
            "missingInclude": "style_includes",
            "unusedVariable": "style_unused_code",
            "unreadVariable": "style_unused_code",
            "unassignedVariable": "rule_6",
            "nullPointer": "rule_5",
            "arrayIndexOutOfBounds": "style_bounds_checking",
            "memoryLeak": "rule_3",
            "resourceLeak": "rule_3",
            "uninitvar": "rule_6",
            "variableScope": "rule_6",
            "redundantAssignment": "rule_10",
            "redundantCondition": "style_logic",
            "redundantPointerOp": "rule_5",
        }
        return mapping.get(rule_id, "style_general")

    def _map_clang_tidy_to_nasa(self, rule_id: str) -> str:
        mapping = {
            "bugprone-assignment-in-if-condition": "rule_9",
            "bugprone-infinite-loop": "rule_2",
            "bugprone-macro-parentheses": "rule_8",
            "bugprone-macro-repeated-side-effects": "rule_8",
            "bugprone-multiple-statement-macro": "rule_8",
            "bugprone-terminating-continue": "rule_1",
            "bugprone-spuriously-missing-initialization": "rule_6",
            "clang-analyzer-unix.Malloc": "rule_3",
            "clang-analyzer-core.NullDereference": "rule_5",
            "clang-analyzer-core.uninitialized.Assign": "rule_6",
        }
        if rule_id in mapping:
            return mapping[rule_id]
        if rule_id.startswith("bugprone-") or rule_id.startswith("clang-analyzer-"):
            return "style_general"
        return "style_general"

    def _map_splint_to_nasa(self, message: str) -> str:
        message_lower = message.lower()
        if "uninitialized" in message_lower:
            return "rule_6"
        if "null" in message_lower:
            return "rule_5"
        if "memory leak" in message_lower or "storage leak" in message_lower:
            return "rule_3"
        if "bound" in message_lower or "array" in message_lower:
            return "style_bounds_checking"
        if "unused" in message_lower:
            return "style_unused_code"
        if "type" in message_lower:
            return "style_types"
        return "style_general"

    def _map_flawfinder_to_nasa(self, description: str) -> str:
        desc_lower = description.lower()
        if "buffer" in desc_lower or "overflow" in desc_lower:
            return "style_bounds_checking"
        if "format" in desc_lower:
            return "style_security"
        if "race" in desc_lower:
            return "style_concurrency"
        if "malloc" in desc_lower or "free" in desc_lower or "alloc" in desc_lower:
            return "rule_3"
        return "style_security"

    def run_all_tools(self, file_path: str) -> Dict[str, List[StaticAnalysisResult]]:
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"C file not found: {file_path}")
        results: Dict[str, List[StaticAnalysisResult]] = {}
        runners = {
            "cobra": self.run_cobra,
            "cppcheck": self.run_cppcheck,
            "clang_tidy": self.run_clang_tidy,
            "splint": self.run_splint,
            "flawfinder": self.run_flawfinder,
        }
        for name, runner in runners.items():
            if self.available.get(name):
                results[name] = runner(str(path))
        return results

    def generate_compliance_report(self, results: Dict[str, List[StaticAnalysisResult]]) -> str:
        report: List[str] = [
            "=" * 60,
            "STATIC ANALYSIS COMPLIANCE REPORT",
            "=" * 60,
            "",
        ]
        total_violations = sum(len(tool_results) for tool_results in results.values())
        report.append(f"Total Violations Found: {total_violations}")
        report.append("")
        report.append("VIOLATIONS BY TOOL:")
        report.append("-" * 25)
        for tool_name, tool_results in results.items():
            report.append(f"{tool_name}: {len(tool_results)} violations")
        report.append("")

        category_counts: Dict[str, int] = {}
        for tool_results in results.values():
            for result in tool_results:
                category_counts[result.category] = category_counts.get(result.category, 0) + 1

        report.append("VIOLATIONS BY CATEGORY:")
        report.append("-" * 25)
        for category, count in sorted(category_counts.items()):
            report.append(f"{category}: {count} violations")
        report.append("")

        if total_violations > 0:
            report.append("DETAILED VIOLATIONS:")
            report.append("-" * 25)
            for tool_name, tool_results in results.items():
                if not tool_results:
                    continue
                report.append(f"\n{tool_name.upper()} VIOLATIONS:")
                for i, result in enumerate(tool_results, 1):
                    report.append(f"  {i}. Line {result.line_number}: {result.message}")
                    report.append(f"     Category: {result.category}")
                    report.append(f"     Severity: {result.severity}")
                    report.append(f"     Confidence: {result.confidence:.2f}")
                    report.append("")
        else:
            report.append("No violations detected (or no tools available).")
            report.append("")
        return "\n".join(report)

    def export_results_json(self, results: Dict[str, List[StaticAnalysisResult]]) -> str:
        file_path = ""
        for tool_results in results.values():
            if tool_results:
                file_path = tool_results[0].file_path
                break
        export_data = {
            "file_path": file_path,
            "tools_used": list(results.keys()),
            "total_violations": sum(len(v) for v in results.values()),
            "results_by_tool": {
                tool_name: [r.to_dict() for r in tool_results]
                for tool_name, tool_results in results.items()
            },
        }
        return json.dumps(export_data, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run static analysis tools for NASA compliance")
    parser.add_argument("--file", required=True, help="C file to analyze")
    parser.add_argument("--output", help="Output file for report")
    parser.add_argument("--json", action="store_true", help="Export results in JSON format")
    parser.add_argument("--config", default="./static_analysis_config.json", help="Configuration file")
    args = parser.parse_args()

    config: Dict[str, Any] = {}
    if os.path.exists(args.config):
        with open(args.config, "r", encoding="utf-8") as handle:
            config = json.load(handle)

    integrator = StaticAnalysisIntegrator(config)
    results = integrator.run_all_tools(args.file)
    payload = (
        integrator.export_results_json(results)
        if args.json
        else integrator.generate_compliance_report(results)
    )
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(payload)
    else:
        print(payload)


if __name__ == "__main__":
    main()
