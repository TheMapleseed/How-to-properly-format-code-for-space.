"""
NASA-aligned Rust Power of 10 intent checker.

Cobra does not ship a Rust P10 library. This peer engine encodes the same
safety intent as rust/architecture.md and rust/compliance_checklist.md.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from .common import CheckReport, Finding, Severity

_LINE_COMMENT = re.compile(r"//.*?$")
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_STRING = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'")

_FN_DEF = re.compile(
    r"^\s*(?:pub(?:\s*\([^)]*\))?\s+)?(?:async\s+)?(?:unsafe\s+)?(?:const\s+)?"
    r"fn\s+(?P<name>[A-Za-z_]\w*)\s*(?:<[^>]*>)?\s*\("
)
_IMPL_FN = re.compile(
    r"^\s*(?:pub(?:\s*\([^)]*\))?\s+)?(?:async\s+)?(?:unsafe\s+)?(?:const\s+)?"
    r"fn\s+(?P<name>[A-Za-z_]\w*)"
)

_HEAP_PATTERNS = [
    (re.compile(r"\bVec\s*<"), "Vec<T> heap allocation"),
    (re.compile(r"\bVec\s*::"), "Vec:: heap allocation"),
    (re.compile(r"\bBox\s*<"), "Box<T> heap allocation"),
    (re.compile(r"\bBox\s*::"), "Box:: heap allocation"),
    (re.compile(r"\bString\b"), "String heap allocation"),
    (re.compile(r"\bvec!\s*\["), "vec! macro heap allocation"),
    (re.compile(r"\bformat!\s*\("), "format! macro heap allocation"),
    (re.compile(r"\bto_string\s*\("), "to_string() heap allocation"),
    (re.compile(r"\bto_owned\s*\("), "to_owned() may allocate"),
    (re.compile(r"\balloc::"), "alloc crate use on flight path"),
    (re.compile(r"\bstd::collections::"), "std collections (heap) on flight path"),
    (re.compile(r"\bHashMap\b|\bHashSet\b|\bBTreeMap\b"), "heap-backed collection"),
]

_PANIC_PATTERNS = [
    (re.compile(r"\.unwrap\s*\("), "unwrap() can panic"),
    (re.compile(r"\.expect\s*\("), "expect() can panic"),
    (re.compile(r"\bpanic!\s*\("), "panic! in flight code"),
    (re.compile(r"\btodo!\s*\("), "todo! in flight code"),
    (re.compile(r"\bunimplemented!\s*\("), "unimplemented! in flight code"),
    (re.compile(r"\bunreachable!\s*\("), "unreachable! — prefer typed error"),
    (re.compile(r"\bassert!\s*\(|\bassert_eq!\s*\(|\bassert_ne!\s*\("), "assert! panics on failure"),
]

_UNBOUNDED = [
    (re.compile(r"\bloop\s*\{"), "bare loop { } — require named bound / timeout exit"),
    (re.compile(r"\bwhile\s+true\b"), "while true — require fixed upper bound"),
    (re.compile(r"\bwhile\s*\(\s*true\s*\)"), "while (true) — require fixed upper bound"),
]


def _strip_noise(source: str) -> str:
    no_block = _BLOCK_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), source)
    no_str = _STRING.sub('""', no_block)
    lines = []
    for line in no_str.splitlines():
        lines.append(_LINE_COMMENT.sub("", line))
    return "\n".join(lines)


def _active_lines(source: str) -> List[Tuple[int, str]]:
    cleaned = _strip_noise(source)
    out: List[Tuple[int, str]] = []
    for idx, line in enumerate(cleaned.splitlines(), 1):
        if line.strip():
            out.append((idx, line))
    return out


def _functions(active: List[Tuple[int, str]]) -> List[Tuple[str, int, int, List[Tuple[int, str]]]]:
    """Return (name, start, end, body_lines) with brace matching."""
    funcs = []
    i = 0
    while i < len(active):
        lineno, text = active[i]
        match = _FN_DEF.match(text) or (
            _IMPL_FN.match(text) if "fn " in text else None
        )
        if not match:
            i += 1
            continue
        name = match.group("name")
        # Find opening brace
        j = i
        brace = 0
        saw_brace = False
        body: List[Tuple[int, str]] = []
        while j < len(active):
            t = active[j][1]
            if "{" in t:
                saw_brace = True
            if saw_brace:
                brace += t.count("{") - t.count("}")
                body.append(active[j])
                if brace <= 0:
                    break
            j += 1
        if saw_brace and body:
            funcs.append((name, lineno, body[-1][0], body))
            i = j + 1
        else:
            i += 1
    return funcs


def check_rust_source(source: str, path: str = "<memory>") -> CheckReport:
    report = CheckReport(
        language="rust",
        path=path,
        engine="tools.checkers.rust_p10 (NASA-aligned peer; not Cobra)",
        notes=[
            "Cobra has no Rust P10 library; this peer checker enforces rust/ Power of 10 intent.",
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
                language="rust",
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

    # Rule 1: recursion
    for name, _start, _end, body in _functions(active):
        call = re.compile(rf"\b{re.escape(name)}\s*\(")
        for lineno, text in body[1:]:  # skip signature line
            if call.search(text):
                add(
                    "p10_1",
                    "No complex control flow / recursion",
                    f"Recursive call to '{name}' detected",
                    Severity.CRITICAL,
                    lineno,
                    "Replace recursion with an iterative, bounded algorithm",
                    text,
                )
                break

    # Rule 2: unbounded loops
    active_by_line = {ln: tx for ln, tx in active}
    for lineno, text in active:
        for pat, desc in _UNBOUNDED:
            if pat.search(text):
                # Only inspect active (non-comment) lines for an explicit bound const.
                window = "\n".join(
                    active_by_line[ln]
                    for ln in range(lineno, lineno + 30)
                    if ln in active_by_line
                )
                if re.search(r"\bMAX_[A-Z0-9_]+\b|\b[A-Z0-9_]+_BOUND\b|\bTIMEOUT_[A-Z0-9_]+\b", window):
                    continue
                add(
                    "p10_2",
                    "Fixed loop bounds",
                    desc,
                    Severity.CRITICAL,
                    lineno,
                    "Bound the loop with a named const maximum and an error/timeout exit",
                    text,
                )

    # Rule 3: heap
    for lineno, text in active:
        for pat, desc in _HEAP_PATTERNS:
            if pat.search(text):
                add(
                    "p10_3",
                    "No heap on flight paths",
                    desc,
                    Severity.CRITICAL,
                    lineno,
                    "Use fixed arrays, static pools, or heapless structures; keep alloc out of flight",
                    text,
                )

    # Rule 4: function length (≤ 50 lines body per checklist)
    for name, start, end, body in _functions(active):
        span = end - start + 1
        if span > 50:
            add(
                "p10_4",
                "Limit function size",
                f"Function '{name}' spans {span} lines (limit 50)",
                Severity.MAJOR,
                start,
                "Split into smaller functions with clear single responsibilities",
            )

    # Panic / unwrap (flight intent — treat as major/critical)
    for lineno, text in active:
        for pat, desc in _PANIC_PATTERNS:
            if pat.search(text):
                sev = Severity.CRITICAL if "panic" in desc or "unwrap" in desc or "expect" in desc else Severity.MAJOR
                add(
                    "p10_flight_panic",
                    "No panics on flight paths",
                    desc,
                    sev,
                    lineno,
                    "Return NasaResult / Option and handle errors explicitly",
                    text,
                )

    # Unsafe without nearby SAFETY comment
    for lineno, text in active:
        if re.search(r"\bunsafe\b", text):
            window = "\n".join(raw_lines[max(0, lineno - 4) : lineno + 2])
            if "SAFETY:" not in window and "Safety:" not in window:
                add(
                    "p10_unsafe",
                    "Inventoried unsafe with SAFETY comment",
                    "unsafe without nearby SAFETY: comment",
                    Severity.MAJOR,
                    lineno,
                    "Document invariant, why sound, and audit ID above the unsafe block",
                    text,
                )

    # Indexing that can panic (skip type arrays like [u8; N] and attributes)
    for lineno, text in active:
        if re.search(r"#\[", text) or " =>" in text:
            continue
        # Remove type-style arrays: [T; N] / [T]
        stripped = re.sub(r"\[\s*[A-Za-z_][\w:]*(?:\s*<[^>]*>)?\s*;\s*[^\]]+\]", "", text)
        stripped = re.sub(r"&\s*\[[^\]]+\]", "", stripped)  # &[u8] params
        if re.search(r"\w+\s*\[\s*[^\]]+\s*\]", stripped) and not re.search(
            r"\bget\s*\(|\bget_mut\s*\(", stripped
        ):
            if re.search(r"^\s*\[", stripped):
                continue
            add(
                "p10_index",
                "Prefer checked indexing",
                "Direct indexing [] can panic on bounds errors",
                Severity.MODERATE,
                lineno,
                "Use get()/get_mut() or bound-check before index",
                text,
            )

    return report


def check_rust_file(path: Path) -> CheckReport:
    source = path.read_text(encoding="utf-8", errors="replace")
    return check_rust_source(source, str(path))
