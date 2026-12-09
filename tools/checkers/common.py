"""Shared finding model for C / Rust / Asm compliance runners."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class Severity(Enum):
    MINOR = "minor"
    MODERATE = "moderate"
    MAJOR = "major"
    CRITICAL = "critical"


@dataclass
class Finding:
    language: str
    rule_id: str
    rule_name: str
    description: str
    severity: Severity
    line_number: int
    suggestion: str
    engine: str
    code_snippet: str = ""

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["severity"] = self.severity.value
        return payload


@dataclass
class CheckReport:
    language: str
    path: str
    engine: str
    findings: List[Finding] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    cobra_detail_file: Optional[str] = None

    @property
    def ok(self) -> bool:
        return not any(
            f.severity in {Severity.CRITICAL, Severity.MAJOR, Severity.MODERATE}
            for f in self.findings
        )

    def score(self) -> int:
        """0–100 score aligned with tools.compliance_checker weighting."""
        if not self.findings:
            return 100
        weights = {
            Severity.CRITICAL: 25,
            Severity.MAJOR: 15,
            Severity.MODERATE: 8,
            Severity.MINOR: 3,
        }
        penalty = sum(weights.get(f.severity, 5) for f in self.findings)
        return max(0, 100 - penalty)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "language": self.language,
            "path": self.path,
            "engine": self.engine,
            "ok": self.ok,
            "score": self.score(),
            "finding_count": len(self.findings),
            "findings": [f.to_dict() for f in self.findings],
            "notes": list(self.notes),
            "cobra_detail_file": self.cobra_detail_file,
        }

    def text(self) -> str:
        lines = [
            f"Language: {self.language}",
            f"Path:     {self.path}",
            f"Engine:   {self.engine}",
            f"Score:    {self.score()}/100",
            f"OK:       {self.ok}",
            f"Findings: {len(self.findings)}",
            "",
        ]
        for note in self.notes:
            lines.append(f"Note: {note}")
        if self.notes:
            lines.append("")
        for i, finding in enumerate(self.findings, 1):
            lines.append(
                f"{i}. [{finding.severity.value}] {finding.rule_id} "
                f"(L{finding.line_number}) — {finding.description}"
            )
            if finding.suggestion:
                lines.append(f"   Fix: {finding.suggestion}")
            if finding.code_snippet:
                lines.append(f"   Code: {finding.code_snippet.strip()}")
            lines.append("")
        if self.cobra_detail_file:
            lines.append(f"Cobra detail file: {self.cobra_detail_file}")
        return "\n".join(lines)
