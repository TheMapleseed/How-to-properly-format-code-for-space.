#!/usr/bin/env python3
"""
NASA C Code Compliance Checker

Deterministic, rule-based checker for Power of 10 and related NASA C style
intent. Prefer this module as the single source of truth for tooling and tests;
ML evaluators should call into it rather than reimplement heuristics.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import List, Optional, Tuple


class Severity(Enum):
    """Violation severity levels."""

    MINOR = "minor"
    MODERATE = "moderate"
    MAJOR = "major"
    CRITICAL = "critical"


@dataclass
class Violation:
    """Represents a coding standard violation."""

    rule_id: str
    rule_name: str
    description: str
    severity: Severity
    line_number: int
    suggestion: str
    code_snippet: str = ""

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["severity"] = self.severity.value
        return payload


_FUNC_DEF_RE = re.compile(
    r"^(?P<ret>[\w\s\*]+?)\s+(?P<name>[A-Za-z_]\w*)\s*\((?P<params>[^)]*)\)\s*(?P<trail>\{)?\s*$"
)
_FOR_RE = re.compile(r"^\s*for\s*\((?P<head>.*)\)\s*\{?\s*$")
_WHILE_RE = re.compile(r"^\s*while\s*\((?P<cond>.*)\)\s*\{?\s*$")
_DECL_RE = re.compile(
    r"^\s*(?:(?:const|volatile|static|extern|register|unsigned|signed|long|short)\s+)*"
    r"(?:void|bool|_Bool|char|int|float|double|size_t|ptrdiff_t|"
    r"u?int(?:8|16|32|64)_t|u?int_fast(?:8|16|32|64)_t|u?int_least(?:8|16|32|64)_t|"
    r"struct\s+\w+|enum\s+\w+|[\w_]+_t)\s+"
    r"(?P<names>[^;]+);"
)


def _strip_line_comment(line: str) -> str:
    if "//" in line:
        return line.split("//", 1)[0]
    return line


class NASAComplianceChecker:
    """Checks C code for compliance with NASA standards."""

    def __init__(self) -> None:
        self.violations: List[Violation] = []
        self.code_lines: List[str] = []
        self._active_lines: List[Tuple[int, str]] = []

    def load_code(self, code: str) -> None:
        """Load code for analysis."""
        self.code_lines = code.split("\n")
        self.violations = []
        self._active_lines = self._build_active_lines(self.code_lines)

    @staticmethod
    def _build_active_lines(lines: List[str]) -> List[Tuple[int, str]]:
        """Return (lineno, code) with comments and string literals neutralized."""
        active: List[Tuple[int, str]] = []
        in_block = False
        for idx, raw in enumerate(lines, 1):
            line = raw
            out: List[str] = []
            i = 0
            while i < len(line):
                if in_block:
                    end = line.find("*/", i)
                    if end < 0:
                        out.append(" " * (len(line) - i))
                        i = len(line)
                    else:
                        out.append(" " * (end + 2 - i))
                        i = end + 2
                        in_block = False
                    continue
                if line.startswith("/*", i):
                    in_block = True
                    out.append("  ")
                    i += 2
                    continue
                if line.startswith("//", i):
                    out.append(" " * (len(line) - i))
                    break
                if line[i] in ('"', "'"):
                    quote = line[i]
                    out.append(" ")
                    i += 1
                    while i < len(line):
                        if line[i] == "\\" and i + 1 < len(line):
                            out.append("  ")
                            i += 2
                            continue
                        ch = line[i]
                        out.append(" ")
                        i += 1
                        if ch == quote:
                            break
                    continue
                out.append(line[i])
                i += 1
            cleaned = "".join(out).rstrip()
            if cleaned.strip():
                active.append((idx, cleaned))
        return active

    def check_all_rules(self) -> List[Violation]:
        """Check Power of 10 and core style rules."""
        self.violations = []
        self._check_rule_1_flow_control()
        self._check_rule_2_loop_bounds()
        self._check_rule_3_dynamic_memory()
        self._check_rule_4_function_parameters()
        self._check_rule_5_pointer_dereferencing()
        self._check_rule_6_variable_declarations()
        self._check_rule_7_single_return()
        self._check_rule_8_preprocessor()
        self._check_rule_9_assignment_expressions()
        self._check_rule_10_multiple_assignments()
        self._check_naming_conventions()
        self._check_function_length()
        self._check_comment_coverage()
        self._check_error_handling()
        self._check_type_safety()
        return self.violations

    def _add(
        self,
        rule_id: str,
        rule_name: str,
        description: str,
        severity: Severity,
        line_number: int,
        suggestion: str,
        snippet: str = "",
    ) -> None:
        self.violations.append(
            Violation(
                rule_id=rule_id,
                rule_name=rule_name,
                description=description,
                severity=severity,
                line_number=line_number,
                suggestion=suggestion,
                code_snippet=snippet.strip(),
            )
        )

    def _functions(self) -> List[Tuple[str, int, int, str, List[Tuple[int, str]]]]:
        """Return (name, start_line, end_line, params, body_active_lines)."""
        functions: List[Tuple[str, int, int, str, List[Tuple[int, str]]]] = []
        i = 0
        while i < len(self._active_lines):
            lineno, text = self._active_lines[i]
            match = _FUNC_DEF_RE.match(text.strip())
            if not match:
                i += 1
                continue
            name = match.group("name")
            if name in {"if", "for", "while", "switch", "return", "sizeof"}:
                i += 1
                continue
            params = match.group("params")
            body: List[Tuple[int, str]] = []
            # Consume opening brace on same or following lines
            brace_balance = text.count("{") - text.count("}")
            j = i + 1
            if brace_balance <= 0:
                # Prototype or next-line brace
                if j < len(self._active_lines) and "{" in self._active_lines[j][1]:
                    brace_balance = self._active_lines[j][1].count("{") - self._active_lines[j][1].count("}")
                    if brace_balance > 0:
                        body.append(self._active_lines[j])
                        j += 1
                    else:
                        i += 1
                        continue
                else:
                    i += 1
                    continue
            while j < len(self._active_lines) and brace_balance > 0:
                bline = self._active_lines[j]
                brace_balance += bline[1].count("{") - bline[1].count("}")
                body.append(bline)
                j += 1
            end_line = body[-1][0] if body else lineno
            functions.append((name, lineno, end_line, params, body))
            i = j
        return functions

    def _check_rule_1_flow_control(self) -> None:
        for lineno, text in self._active_lines:
            if re.search(r"\bgoto\b", text):
                self._add(
                    "rule_1",
                    "Avoid Complex Flow Control",
                    "Use of goto statement detected",
                    Severity.CRITICAL,
                    lineno,
                    "Replace goto with structured control flow",
                    text,
                )
            if re.search(r"\b(setjmp|longjmp)\s*\(", text):
                self._add(
                    "rule_1",
                    "Avoid Complex Flow Control",
                    "Use of setjmp/longjmp detected",
                    Severity.CRITICAL,
                    lineno,
                    "Use structured error handling instead",
                    text,
                )

        for name, start, _end, _params, body in self._functions():
            call_re = re.compile(rf"\b{re.escape(name)}\s*\(")
            for lineno, text in body:
                if call_re.search(text):
                    self._add(
                        "rule_1",
                        "Avoid Complex Flow Control",
                        f"Recursive call to '{name}' detected",
                        Severity.CRITICAL,
                        lineno,
                        "Use an iterative approach instead of recursion",
                        text,
                    )
                    break

    def _loop_has_bound(self, cond: str, body: List[Tuple[int, str]]) -> bool:
        cond_l = cond.lower()
        if re.search(r"\b(true|1|!0)\b", cond_l):
            return False
        if any(op in cond for op in ("<", ">", "<=", ">=", "!=")):
            return True
        # Nearby bound / counter patterns in body
        window = "\n".join(t for _, t in body[:40])
        if re.search(r"\b(MAX_|_MAX|count|limit|bound|size|length|iters?|n_?\w*)\b", window, re.I):
            if re.search(r"(\+\+|--|\+=|-=)", window):
                return True
        return False

    def _extract_loop_bodies(self) -> List[Tuple[int, str, str, List[Tuple[int, str]]]]:
        """Return (lineno, kind, condition_or_head, body_lines)."""
        loops: List[Tuple[int, str, str, List[Tuple[int, str]]]] = []
        i = 0
        while i < len(self._active_lines):
            lineno, text = self._active_lines[i]
            kind = None
            head = ""
            while_m = _WHILE_RE.match(text)
            for_m = _FOR_RE.match(text)
            if while_m:
                kind, head = "while", while_m.group("cond")
            elif for_m:
                kind, head = "for", for_m.group("head")
            if not kind:
                i += 1
                continue
            brace_balance = text.count("{") - text.count("}")
            body: List[Tuple[int, str]] = []
            j = i + 1
            if brace_balance <= 0 and j < len(self._active_lines) and "{" in self._active_lines[j][1]:
                brace_balance = self._active_lines[j][1].count("{") - self._active_lines[j][1].count("}")
                body.append(self._active_lines[j])
                j += 1
            while j < len(self._active_lines) and brace_balance > 0:
                bline = self._active_lines[j]
                brace_balance += bline[1].count("{") - bline[1].count("}")
                body.append(bline)
                j += 1
            loops.append((lineno, kind, head, body))
            i = max(j, i + 1)
        return loops

    def _check_rule_2_loop_bounds(self) -> None:
        for lineno, kind, head, body in self._extract_loop_bodies():
            if kind == "for":
                # for(;;) or missing condition
                parts = [p.strip() for p in head.split(";")]
                if len(parts) >= 2 and parts[1] == "":
                    self._add(
                        "rule_2",
                        "Fixed Loop Bounds",
                        "for-loop with empty condition (unbounded) detected",
                        Severity.MAJOR,
                        lineno,
                        "Provide an explicit loop termination condition",
                        head,
                    )
                continue
            if not self._loop_has_bound(head, body):
                self._add(
                    "rule_2",
                    "Fixed Loop Bounds",
                    "Loop without a clear upper bound detected",
                    Severity.MAJOR,
                    lineno,
                    "Add a compile-time or explicit counter upper bound",
                    head,
                )

    def _check_rule_3_dynamic_memory(self) -> None:
        alloc_re = re.compile(r"\b(malloc|calloc|realloc|free|alloca)\s*\(")
        for lineno, text in self._active_lines:
            if alloc_re.search(text):
                self._add(
                    "rule_3",
                    "No Dynamic Memory",
                    "Dynamic memory allocation/deallocation detected",
                    Severity.CRITICAL,
                    lineno,
                    "Use static or stack allocation with fixed bounds",
                    text,
                )

    def _check_rule_4_function_parameters(self) -> None:
        for name, start, _end, params, _body in self._functions():
            if name == "main":
                continue
            cleaned = params.strip()
            if cleaned in {"", "void"}:
                continue
            # Ignore when a single struct/param type is used with commas inside macros rarely
            parts = [p.strip() for p in cleaned.split(",") if p.strip()]
            if len(parts) > 2:
                self._add(
                    "rule_4",
                    "Function Parameters",
                    f"Function '{name}' has {len(parts)} parameters",
                    Severity.MAJOR,
                    start,
                    "Group related parameters into a structure",
                    f"{name}({params})",
                )

    def _check_rule_5_pointer_dereferencing(self) -> None:
        for lineno, text in self._active_lines:
            if re.search(r"(?:\*\s*){3,}\w+", text) or "***" in text:
                self._add(
                    "rule_5",
                    "Pointer Dereferencing",
                    "More than 2 levels of pointer indirection detected",
                    Severity.MAJOR,
                    lineno,
                    "Limit pointer indirection to at most two levels",
                    text,
                )

    def _check_rule_6_variable_declarations(self) -> None:
        for name, start, _end, _params, body in self._functions():
            seen_statement = False
            for lineno, text in body:
                stripped = text.strip()
                if stripped in {"{", "}"} or stripped.startswith("#"):
                    continue
                if _DECL_RE.match(stripped) or re.match(
                    r"^\s*(?:const\s+)?(?:struct|enum)\s+\w+\s+\w+", stripped
                ):
                    if seen_statement:
                        self._add(
                            "rule_6",
                            "Variable Declarations",
                            f"Declaration after statements in '{name}'",
                            Severity.MINOR,
                            lineno,
                            "Declare variables at the beginning of the scope",
                            text,
                        )
                    continue
                # Typedef / labels ignored lightly
                if stripped.endswith(":") and not stripped.startswith("case"):
                    continue
                seen_statement = True

    def _check_rule_7_single_return(self) -> None:
        for name, start, _end, _params, body in self._functions():
            returns = [
                (ln, tx)
                for ln, tx in body
                if re.search(r"\breturn\b", tx)
            ]
            if len(returns) > 1:
                self._add(
                    "rule_7",
                    "Single Return Point",
                    f"Function '{name}' has {len(returns)} return statements",
                    Severity.MODERATE,
                    start,
                    "Use a single return with a result variable",
                    returns[0][1],
                )

    def _check_rule_8_preprocessor(self) -> None:
        for idx, raw in enumerate(self.code_lines, 1):
            stripped = raw.strip()
            if not stripped.startswith("#"):
                continue
            if stripped.startswith("#include"):
                continue
            if stripped.startswith("#pragma") and "once" in stripped:
                continue
            self._add(
                "rule_8",
                "Preprocessor Usage",
                "Preprocessor directive other than #include detected",
                Severity.MINOR,
                idx,
                "Prefer const / enums over macros where possible",
                stripped,
            )

    def _check_rule_9_assignment_expressions(self) -> None:
        for lineno, text in self._active_lines:
            if re.search(r"\b(while|if)\s*\([^;)]*=[^=][^)]*\)", text):
                self._add(
                    "rule_9",
                    "Assignment in Expressions",
                    "Assignment inside conditional expression detected",
                    Severity.MODERATE,
                    lineno,
                    "Separate assignment from the condition check",
                    text,
                )

    def _check_rule_10_multiple_assignments(self) -> None:
        for lineno, text in self._active_lines:
            # Ignore comparisons and operators
            if "==" in text or "!=" in text or "<=" in text or ">=" in text:
                # still allow chained assigns beside comparisons rarely
                pass
            # Match a = b = c patterns
            if re.search(r"[A-Za-z_]\w*\s*=\s*[A-Za-z_0-9\(\*][^=;]*=\s*", text):
                if "==" not in text:
                    self._add(
                        "rule_10",
                        "Multiple Assignments",
                        "Multiple assignments in a single statement detected",
                        Severity.MINOR,
                        lineno,
                        "Use separate assignment statements",
                        text,
                    )

    def _check_naming_conventions(self) -> None:
        allowed_short = {"i", "j", "k", "n", "x", "y", "z", "fd", "id"}
        for lineno, text in self._active_lines:
            for match in re.finditer(
                r"\b(?:int|char|float|double|uint\d+_t|int\d+_t)\s+([A-Za-z_]\w*)\b",
                text,
            ):
                name = match.group(1)
                if len(name) < 3 and name not in allowed_short:
                    self._add(
                        "style_naming",
                        "Naming Conventions",
                        f"Variable name '{name}' is too short / non-descriptive",
                        Severity.MINOR,
                        lineno,
                        "Use descriptive variable names",
                        text,
                    )

    def _check_function_length(self) -> None:
        for name, start, end, _params, _body in self._functions():
            length = end - start + 1
            if length > 50:
                self._add(
                    "style_function_length",
                    "Function Length",
                    f"Function '{name}' is {length} lines (limit 50)",
                    Severity.MODERATE,
                    start,
                    "Split into smaller functions",
                    name,
                )

    def _check_comment_coverage(self) -> None:
        for name, start, _end, _params, _body in self._functions():
            if name == "main":
                continue
            has_comment = False
            for look in range(max(0, start - 4), start):
                raw = self.code_lines[look].strip()
                if raw.startswith("//") or raw.startswith("/*") or raw.startswith("*"):
                    has_comment = True
                    break
            if not has_comment:
                self._add(
                    "style_comments",
                    "Comment Coverage",
                    f"Function '{name}' lacks a header comment",
                    Severity.MINOR,
                    start,
                    "Add a header comment describing purpose, parameters, and return",
                    name,
                )

    def _check_error_handling(self) -> None:
        for name, start, _end, _params, body in self._functions():
            # Only advise on void functions that perform fallible-looking calls
            # Heuristic kept soft to avoid noise.
            ret_line = self.code_lines[start - 1]
            if not re.search(r"\bvoid\s+" + re.escape(name) + r"\s*\(", ret_line):
                continue
            body_text = "\n".join(t for _, t in body).lower()
            if any(tok in body_text for tok in ("malloc", "fopen", "read", "write", "ioctl")):
                if "error" not in body_text and "status" not in body_text:
                    self._add(
                        "style_error_handling",
                        "Error Handling",
                        f"Void function '{name}' performs fallible operations without visible error handling",
                        Severity.MINOR,
                        start,
                        "Return an error code or document why errors are impossible",
                        name,
                    )

    def _check_type_safety(self) -> None:
        has_stdint = any(
            "#include" in raw and "stdint.h" in raw for raw in self.code_lines
        )
        if has_stdint:
            return
        for lineno, text in self._active_lines:
            if re.search(r"\bint\s+[A-Za-z_]\w*", text) and "main" not in text:
                self._add(
                    "style_type_safety",
                    "Type Safety",
                    "Use of plain 'int' without stdint.h in translation unit",
                    Severity.MINOR,
                    lineno,
                    "Include stdint.h and prefer exact-width types",
                    text,
                )
                break

    def calculate_compliance_score(self) -> int:
        """Calculate overall compliance score."""
        if not self.violations:
            return 100
        base_score = 100
        severity_penalties = {
            Severity.MINOR: 2,
            Severity.MODERATE: 5,
            Severity.MAJOR: 10,
            Severity.CRITICAL: 15,
        }
        for violation in self.violations:
            base_score -= severity_penalties.get(violation.severity, 5)
        return max(0, base_score)

    def get_compliance_level(self) -> str:
        """Get compliance level based on score."""
        score = self.calculate_compliance_score()
        if score >= 90:
            return "fully_compliant"
        if score >= 80:
            return "minor_issues"
        if score >= 70:
            return "moderate_issues"
        if score >= 60:
            return "major_issues"
        return "non_compliant"

    def generate_report(self) -> str:
        """Generate compliance report."""
        report: List[str] = []
        report.append("=" * 60)
        report.append("NASA C CODE COMPLIANCE REPORT")
        report.append("=" * 60)
        report.append("")
        score = self.calculate_compliance_score()
        level = self.get_compliance_level()
        report.append(f"Overall Compliance Score: {score}/100")
        report.append(f"Compliance Level: {level.replace('_', ' ').title()}")
        report.append(f"Total Violations: {len(self.violations)}")
        report.append("")
        if self.violations:
            severity_counts = {}
            for violation in self.violations:
                severity_counts[violation.severity] = severity_counts.get(violation.severity, 0) + 1
            report.append("VIOLATIONS BY SEVERITY:")
            report.append("-" * 25)
            for severity in Severity:
                count = severity_counts.get(severity, 0)
                if count > 0:
                    report.append(f"{severity.value.title()}: {count}")
            report.append("")
            report.append("DETAILED VIOLATIONS:")
            report.append("-" * 25)
            for i, violation in enumerate(self.violations, 1):
                report.append(f"{i}. {violation.rule_name} (Line {violation.line_number})")
                report.append(f"   Severity: {violation.severity.value.title()}")
                report.append(f"   Description: {violation.description}")
                report.append(f"   Suggestion: {violation.suggestion}")
                if violation.code_snippet:
                    report.append(f"   Code: {violation.code_snippet}")
                report.append("")
        else:
            report.append("No rule violations detected!")
            report.append("")
        return "\n".join(report)


def _safe_resolve_path(path_str: str, *, must_exist: bool = False) -> Path:
    path = Path(path_str).expanduser().resolve()
    if must_exist and not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    return path


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Check C code for NASA compliance")
    parser.add_argument("--code-file", help="Path to C code file")
    parser.add_argument("--code-string", help="C code as string")
    parser.add_argument("--output-file", help="Output file for report")
    parser.add_argument("--json", action="store_true", help="Output results in JSON format")
    args = parser.parse_args()

    if not args.code_file and not args.code_string:
        print("Error: Must provide either --code-file or --code-string", file=sys.stderr)
        sys.exit(1)

    if args.code_file:
        code_path = _safe_resolve_path(args.code_file, must_exist=True)
        code = code_path.read_text(encoding="utf-8", errors="replace")
    else:
        code = args.code_string

    checker = NASAComplianceChecker()
    checker.load_code(code)
    violations = checker.check_all_rules()

    if args.json:
        result = {
            "compliance_score": checker.calculate_compliance_score(),
            "compliance_level": checker.get_compliance_level(),
            "total_violations": len(violations),
            "violations": [v.to_dict() for v in violations],
        }
        payload = json.dumps(result, indent=2)
        if args.output_file:
            out = _safe_resolve_path(args.output_file)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(payload + "\n", encoding="utf-8")
        else:
            print(payload)
    else:
        report = checker.generate_report()
        if args.output_file:
            out = _safe_resolve_path(args.output_file)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(report + "\n", encoding="utf-8")
            print(f"Report saved to {out}")
        else:
            print(report)


if __name__ == "__main__":
    main()
