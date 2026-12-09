"""
C compliance via NASA/JPL-origin Cobra (p10 / jpl), with optional heuristic fallback.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Optional

from .common import CheckReport, Finding, Severity

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _map_rule(title: str, ruleset: str) -> tuple[str, str]:
    lower = title.lower()
    if "rule 1" in lower or "control flow" in lower or "recursion" in lower or "goto" in lower:
        return "p10_1", title
    if "rule 2" in lower or ("loop" in lower and "bound" in lower):
        return "p10_2", title
    if "rule 3" in lower or "dynamic memory" in lower or "allocation" in lower:
        return "p10_3", title
    if "rule 4" in lower or "75 lines" in lower:
        return "p10_4", title
    if "rule 5" in lower or "assert" in lower:
        return "p10_5", title
    if "rule 6" in lower or "scope" in lower or "global" in lower:
        return "p10_6", title
    if "rule 7" in lower or "return value" in lower:
        return "p10_7", title
    if "rule 8" in lower or "preprocessor" in lower:
        return "p10_8", title
    if "rule 9" in lower or "dereferenc" in lower:
        return "p10_9", title
    return f"cobra_{ruleset}", title


def _parse_cobra_detail(detail: Path, source_path: str, ruleset: str) -> List[Finding]:
    """Parse Cobra detail files into one finding per hit block (not every dump line)."""
    findings: List[Finding] = []
    if not detail.is_file():
        return findings
    current_rule = f"cobra_{ruleset}"
    current_name = current_rule
    pending_line: Optional[int] = None
    for line in detail.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("==="):
            current_rule, current_name = _map_rule(line.strip("= ").strip(), ruleset)
            pending_line = None
            continue
        # Hit header: "1: 9" or "2: 2..5 (3 lines)"
        header = re.match(r"^(\d+):\s+(\d+)(?:\.\.(\d+))?", line.strip())
        if header:
            pending_line = int(header.group(2))
            continue
        if pending_line is None:
            continue
        snippet_match = re.match(r"^\s+\d+\s+(.*\S)\s*$", line)
        if not snippet_match:
            continue
        snippet = snippet_match.group(1).strip()
        findings.append(
            Finding(
                language="c",
                rule_id=current_rule,
                rule_name=current_name,
                description=f"{current_name}: {snippet}",
                severity=Severity.CRITICAL
                if current_rule in {"p10_1", "p10_2", "p10_3"}
                else Severity.MAJOR,
                line_number=pending_line,
                suggestion="See Cobra detail output and C/power_of_10.md",
                engine=f"cobra -f {ruleset}",
                code_snippet=snippet,
            )
        )
        pending_line = None  # one representative snippet per hit
    return findings


def check_c_file(
    path: Path,
    *,
    ruleset: str = "p10",
    also_heuristics: bool = False,
    also_jpl: bool = False,
) -> CheckReport:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    report = CheckReport(
        language="c",
        path=str(path),
        engine=f"cobra -f {ruleset}",
        notes=[
            "Cobra is the authoritative NASA/JPL-origin checker for C Power of 10 / JPL rules.",
        ],
    )

    try:
        from tools.cobra_check import run_cobra
    except ImportError as exc:
        report.notes.append(f"Cobra wrapper unavailable: {exc}")
        report.notes.append("Run tools/setup_cobra.sh")
        if also_heuristics:
            return _heuristic_c(path, report)
        return report

    rulesets = [ruleset]
    if also_jpl and ruleset != "jpl":
        rulesets.append("jpl")

    detail_files: List[str] = []
    for rs in rulesets:
        try:
            proc = run_cobra([path], ruleset=rs)
        except Exception as exc:
            report.notes.append(f"Cobra ({rs}) failed: {exc}")
            continue
        detail_name = "_P10_.txt" if rs.startswith("p10") else "_JPL_.txt"
        if rs == "jpl":
            detail_name = "_JPL_.txt"
        detail = Path.cwd() / detail_name
        if detail.is_file() and detail.stat().st_size > 0:
            detail_files.append(str(detail))
            report.findings.extend(_parse_cobra_detail(detail, str(path), rs))
        elif proc.stdout:
            # Capture summary lines when detail missing
            for line in proc.stdout.splitlines():
                if "Rule" in line or "patterns ::" in line:
                    report.findings.append(
                        Finding(
                            language="c",
                            rule_id=f"cobra_{rs}",
                            rule_name=rs,
                            description=line.strip(),
                            severity=Severity.MAJOR,
                            line_number=0,
                            suggestion="Inspect Cobra stdout / detail file",
                            engine=f"cobra -f {rs}",
                        )
                    )
        if proc.stderr and "scope_check: command not found" in proc.stderr:
            report.notes.append("scope_check missing from PATH — run tools/setup_cobra.sh")

    if detail_files:
        report.cobra_detail_file = detail_files[0]

    if also_heuristics:
        heur = _heuristic_c(path, None)
        # Avoid duplicate coarse hits; keep heuristic-only rule ids prefixed
        for finding in heur.findings:
            finding.engine = "tools.compliance_checker (heuristic)"
            report.findings.append(finding)
        report.notes.append("Heuristic checker findings included (secondary to Cobra).")
        report.engine = f"cobra -f {ruleset} + heuristics"

    return report


def _heuristic_c(path: Path, base: Optional[CheckReport]) -> CheckReport:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from tools.compliance_checker import NASAComplianceChecker

    report = base or CheckReport(
        language="c",
        path=str(path),
        engine="tools.compliance_checker (heuristic)",
        notes=["Cobra unavailable; using local heuristics only."],
    )
    source = path.read_text(encoding="utf-8", errors="replace")
    checker = NASAComplianceChecker()
    checker.load_code(source)
    for violation in checker.check_all_rules():
        report.findings.append(
            Finding(
                language="c",
                rule_id=violation.rule_id,
                rule_name=violation.rule_name,
                description=violation.description,
                severity=Severity(violation.severity.value),
                line_number=violation.line_number,
                suggestion=violation.suggestion,
                engine="tools.compliance_checker (heuristic)",
                code_snippet=violation.code_snippet,
            )
        )
    return report
