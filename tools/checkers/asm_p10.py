"""
NASA-aligned Assembly Power of 10 intent checker.

Cobra does not ship an assembly P10 library (it only flags asm embedded in C).
This peer engine encodes asm/architecture.md and asm/compliance_checklist.md.
Supports common GAS / Clang-asm / ARM / RISC-V / x86 textual patterns.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from .common import CheckReport, Finding, Severity

_COMMENT_LINE = re.compile(r"^\s*([;#]|//|@)")
_INLINE_COMMENT = re.compile(r"([;#]|//|@).*$")

# Infinite / tight poll loops without an obvious bound nearby
_TIGHT_LOOP = [
    re.compile(r"\bb\s+\.\s*$", re.I),  # b .
    re.compile(r"\bb(?:eq|ne|cs|cc|hs|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)?\s+\.\s*$", re.I),
    re.compile(r"\bb(?:eq|ne|cs|cc|hs|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)?\s+\d+b\b", re.I),
    re.compile(r"\bjmp\s+\$\s*$", re.I),
    re.compile(r"\bjmp\s+\.\s*$", re.I),
    re.compile(r"\bj\s+\d+b\b", re.I),  # RISC-V-ish local back-edge
]

# Computed / unchecked indirect control flow
_INDIRECT_JUMP = [
    re.compile(r"\bbr\s+x\d+\b", re.I),
    re.compile(r"\bbx\s+r\d+\b", re.I),
    re.compile(r"\bblr\s+x\d+\b", re.I),  # ok for calls sometimes — still flag for review
    re.compile(r"\bjmp\s+\*", re.I),
    re.compile(r"\bjr\s+\w+", re.I),  # RISC-V
]

_HEAP = [
    re.compile(r"\b(malloc|free|sbrk|brk|realloc|calloc)\b", re.I),
    re.compile(r"\bheap\b", re.I),
]

_SELF_MOD = [
    re.compile(r"\b(str|strb|strh|stp)\b.*\b(pc|lr)\b", re.I),
    re.compile(r"\.text\b.*\b(write|store)\b", re.I),
]


def _active_lines(source: str) -> List[Tuple[int, str, str]]:
    """Return (lineno, stripped_code, original)."""
    out: List[Tuple[int, str, str]] = []
    for idx, raw in enumerate(source.splitlines(), 1):
        if _COMMENT_LINE.match(raw):
            continue
        code = _INLINE_COMMENT.sub("", raw).rstrip()
        if code.strip():
            out.append((idx, code, raw))
    return out


def check_asm_source(source: str, path: str = "<memory>") -> CheckReport:
    report = CheckReport(
        language="asm",
        path=path,
        engine="tools.checkers.asm_p10 (NASA-aligned peer; not Cobra)",
        notes=[
            "Cobra has no assembly P10 library; this peer checker enforces asm/ Power of 10 intent.",
            "ISA dialects vary — treat findings as review gates, then confirm on listings.",
        ],
    )
    active = _active_lines(source)
    raw_lines = source.splitlines()

    def add(
        rule_id: str,
        rule_name: str,
        description: str,
        severity: Severity,
        line: int,
        suggestion: str,
        snippet: str = "",
    ) -> None:
        report.findings.append(
            Finding(
                language="asm",
                rule_id=rule_id,
                rule_name=rule_name,
                description=description,
                severity=severity,
                line_number=line,
                suggestion=suggestion,
                engine=report.engine,
                code_snippet=snippet,
            )
        )

    # File header present?
    header = "\n".join(raw_lines[:40])
    if not re.search(r"(purpose|abi|clobber|stack|bound)", header, re.I):
        add(
            "asm_header",
            "Routine/file header discipline",
            "Missing purpose/ABI/bounds/clobber documentation in file header",
            Severity.MODERATE,
            1,
            "Add file + exported-symbol headers per asm/style_formatting.md",
        )

    # Rule 2: tight loops without bound
    for lineno, code, raw in active:
        for pat in _TIGHT_LOOP:
            if pat.search(code):
                window = "\n".join(raw_lines[max(0, lineno - 15) : lineno + 5])
                if re.search(r"\bMAX_[A-Z0-9_]+\b|\bTIMEOUT\b|\bBOUND\b|\.equ\b.*MAX", window, re.I):
                    continue
                add(
                    "p10_2",
                    "Fixed loop bounds",
                    "Tight poll/branch loop without named max/timeout nearby",
                    Severity.CRITICAL,
                    lineno,
                    "Initialize a named MAX_* counter and take an error return on expiry",
                    raw,
                )

    # Rule 1: indirect jumps
    for lineno, code, raw in active:
        for pat in _INDIRECT_JUMP:
            if pat.search(code):
                window = "\n".join(raw_lines[max(0, lineno - 10) : lineno + 2])
                if re.search(r"\b(N_HANDLERS|HANDLER_COUNT|MAX_.*IDX|bounds?\s*check)\b", window, re.I):
                    continue
                add(
                    "p10_1",
                    "No unchecked computed control flow",
                    "Indirect/computed branch — require fixed table + bounds check",
                    Severity.CRITICAL,
                    lineno,
                    "Use a read-only handler table with an explicit unsigned index check",
                    raw,
                )

    # Rule 3: heap
    for lineno, code, raw in active:
        for pat in _HEAP:
            if pat.search(code):
                add(
                    "p10_3",
                    "No dynamic allocation",
                    "Heap or allocator symbol referenced in assembly",
                    Severity.CRITICAL,
                    lineno,
                    "Use static buffers/sections sized at link time",
                    raw,
                )

    # Self-modifying hints
    for lineno, code, raw in active:
        for pat in _SELF_MOD:
            if pat.search(code):
                add(
                    "p10_smc",
                    "No self-modifying code",
                    "Possible self-modifying / store via PC pattern",
                    Severity.CRITICAL,
                    lineno,
                    "Keep code immutable; use data sections for writable state",
                    raw,
                )

    # Application logic smell: dense conditional trees / many local labels in one file
    local_labels = [
        ln
        for ln, code, _ in active
        if re.match(r"^\d+\s*:", code) or re.match(r"^\.L\d+", code)
    ]
    if len(local_labels) > 40:
        add(
            "asm_complexity",
            "Keep asm as thin leaves",
            f"High local-label count ({len(local_labels)}) — possible app logic in asm",
            Severity.MAJOR,
            local_labels[0],
            "Move policy/FDIR to C or NASA-aligned Rust; keep asm for boot/ISR/leaves",
        )

    # Recursion-ish: bl to same label name defined in file (simple)
    defs = {}
    for lineno, code, _ in active:
        m = re.match(r"^([A-Za-z_][\w.]*)\s*:", code)
        if m:
            defs[m.group(1)] = lineno
    for lineno, code, raw in active:
        m = re.search(r"\b(bl|call|jal)\s+([A-Za-z_][\w.]*)", code, re.I)
        if not m:
            continue
        target = m.group(2)
        if target in defs:
            # Same-file call: flag if within the same routine window (~80 lines)
            if abs(lineno - defs[target]) < 80 and lineno > defs[target]:
                # Could be normal helper — only flag if calling own entry (approx)
                if target.startswith((".", "L")):
                    continue
                add(
                    "p10_1",
                    "No recursion",
                    f"Call to '{target}' in same assembly unit — verify non-recursive",
                    Severity.MODERATE,
                    lineno,
                    "Ensure leaf/non-recursive call graph; document max depth 1 if mutual",
                    raw,
                )

    return report


def check_asm_file(path: Path) -> CheckReport:
    source = path.read_text(encoding="utf-8", errors="replace")
    return check_asm_source(source, str(path))
