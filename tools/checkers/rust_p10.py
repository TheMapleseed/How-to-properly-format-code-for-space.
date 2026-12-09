"""
NASA-aligned Rust Power of 10 compliance checker.

Forces the same *shapes* as C/power_of_10.md via rust/power_of_10.md and
rust/c_to_rust_mapping.md. Cobra has no Rust P10 library — this peer engine
is the mechanical gate for Rust flight code in this repository.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Tuple

from .common import CheckReport, Finding, Severity

_LINE_COMMENT = re.compile(r"//.*?$")
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_STRING = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'")

_FN_DEF_LINE = re.compile(
    r"^\s*(?:pub(?:\s*\([^)]*\))?\s+)?(?:async\s+)?(?:unsafe\s+)?(?:const\s+)?"
    r"fn\s+(?P<name>[A-Za-z_]\w*)\s*(?:<[^>]*>)?\s*\((?P<params>.*)$"
)

_HEAP_PATTERNS = [
    (re.compile(r"\bVec\s*<"), "Vec<T> heap allocation"),
    (re.compile(r"\bVec\s*::"), "Vec:: heap allocation"),
    (re.compile(r"\bBox\s*<"), "Box<T> heap allocation"),
    (re.compile(r"\bBox\s*::"), "Box:: heap allocation"),
    (re.compile(r"\bString\b"), "String heap allocation"),
    (re.compile(r"\bstr\s*::\s*to_owned\b|\bto_string\s*\("), "String-producing allocation"),
    (re.compile(r"\bvec!\s*\["), "vec! macro heap allocation"),
    (re.compile(r"\bformat!\s*\("), "format! macro heap allocation"),
    (re.compile(r"\balloc::"), "alloc crate use on flight path"),
    (re.compile(r"\bstd::collections::"), "std collections (heap) on flight path"),
    (re.compile(r"\bHashMap\b|\bHashSet\b|\bBTreeMap\b|\bBTreeSet\b"), "heap-backed collection"),
    (re.compile(r"\bRc\s*<|\bArc\s*<|\bCow\s*<"), "shared/COW heap-backed smart pointer"),
    (re.compile(r"\bBinaryHeap\b|\bLinkedList\b|\bVecDeque\b"), "heap-backed collection"),
]

_PANIC_PATTERNS = [
    (re.compile(r"\.unwrap\s*\("), "unwrap() can panic"),
    (re.compile(r"\.expect\s*\("), "expect() can panic"),
    (re.compile(r"\bpanic!\s*\("), "panic! in flight code"),
    (re.compile(r"\btodo!\s*\("), "todo! in flight code"),
    (re.compile(r"\bunimplemented!\s*\("), "unimplemented! in flight code"),
    (re.compile(r"\bunreachable!\s*\("), "unreachable! — prefer typed error"),
    (re.compile(r"\bassert!\s*\(|\bassert_eq!\s*\(|\bassert_ne!\s*\("), "assert! panics on failure"),
    (re.compile(r"\bcatch_unwind\s*\("), "catch_unwind used as control flow"),
]

_UNBOUNDED = [
    (re.compile(r"\bloop\s*\{"), "bare loop { } — require named bound / timeout exit"),
    (re.compile(r"\bwhile\s+true\b"), "while true — require fixed upper bound"),
    (re.compile(r"\bwhile\s*\(\s*true\s*\)"), "while (true) — require fixed upper bound"),
    (re.compile(r"\bwhile\s+let\b"), "while let — require named iteration cap / take(MAX)"),
]

_STD_FLIGHT = re.compile(r"^\s*use\s+std::")
_GLOB_IMPORT = re.compile(r"^\s*use\s+.+::\*\s*;")
_THREAD_SPAWN = re.compile(r"\bthread\s*::\s*spawn\b|\bstd\s*::\s*thread\s*::\s*spawn\b")
_RAW_MULTI = re.compile(r"\*(?:mut|const)\s+\*(?:mut|const)\b|\*\s*\*\s*(?:mut|const)?\s*\w")
_TRANSMUTE = re.compile(r"\bmem\s*::\s*transmute\b|\btransmute\s*\(")
_MAYBE_UNINIT = re.compile(r"\bMaybeUninit\b")
_FN_PTR = re.compile(r"\bfn\s*\(|\bdyn\s+")


def _strip_noise(source: str) -> str:
    no_block = _BLOCK_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), source)
    no_str = _STRING.sub('""', no_block)
    return "\n".join(_LINE_COMMENT.sub("", line) for line in no_str.splitlines())


def _active_lines(source: str) -> List[Tuple[int, str]]:
    cleaned = _strip_noise(source)
    out: List[Tuple[int, str]] = []
    for idx, line in enumerate(cleaned.splitlines(), 1):
        if line.strip():
            out.append((idx, line))
    return out


def _count_params(param_blob: str) -> int:
    """Count parameters; `self` / `&self` / `&mut self` count as one."""
    blob = param_blob.strip()
    if not blob or blob == ")":
        return 0
    # Trim trailing `{` fragments and incomplete lines
    if ")" in blob:
        blob = blob.split(")", 1)[0]
    parts = []
    depth = 0
    current: List[str] = []
    for ch in blob:
        if ch in "<([":
            depth += 1
        elif ch in ">)]":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            part = "".join(current).strip()
            if part:
                parts.append(part)
            current = []
            continue
        current.append(ch)
    tail = "".join(current).strip()
    if tail:
        parts.append(tail)
    return len(parts)


def _functions(active: List[Tuple[int, str]]) -> List[Tuple[str, int, int, str, List[Tuple[int, str]]]]:
    """Return (name, start, end, params, body_lines)."""
    funcs = []
    i = 0
    while i < len(active):
        lineno, text = active[i]
        match = _FN_DEF_LINE.match(text)
        if not match:
            i += 1
            continue
        name = match.group("name")
        params = match.group("params")
        # Gather params across lines until ')' then body
        j = i
        param_buf = params
        while j < len(active) and ")" not in param_buf.split("{", 1)[0]:
            j += 1
            if j < len(active):
                param_buf += " " + active[j][1]
        # Body braces
        brace = 0
        saw_brace = False
        body: List[Tuple[int, str]] = []
        k = i
        while k < len(active):
            t = active[k][1]
            if "{" in t:
                saw_brace = True
            if saw_brace:
                brace += t.count("{") - t.count("}")
                body.append(active[k])
                if brace <= 0:
                    break
            k += 1
        if saw_brace and body:
            # Clean params to text before `{`
            clean_params = param_buf.split("{", 1)[0]
            if ")" in clean_params:
                clean_params = clean_params[: clean_params.rfind(")")]
            funcs.append((name, lineno, body[-1][0], clean_params, body))
            i = k + 1
        else:
            i += 1
    return funcs


def _has_bound_nearby(active_by_line: dict, lineno: int, span: int = 35) -> bool:
    window = "\n".join(
        active_by_line[ln]
        for ln in range(max(1, lineno - 5), lineno + span)
        if ln in active_by_line
    )
    return bool(
        re.search(
            r"\bMAX_[A-Z0-9_]+\b|\b[A-Z0-9_]+_BOUND\b|\bTIMEOUT_[A-Z0-9_]+\b|\b\.take\s*\(\s*[A-Z0-9_]+",
            window,
        )
    )


def check_rust_source(source: str, path: str = "<memory>") -> CheckReport:
    report = CheckReport(
        language="rust",
        path=path,
        engine="tools.checkers.rust_p10 (NASA P10 Rust peer — forces C-equivalent shapes)",
        notes=[
            "Enforces rust/power_of_10.md shapes. Pair with rust/clippy.toml and flight_lints.toml.",
            "Cobra has no Rust library; this peer is the mechanical P10 gate for Rust.",
        ],
    )
    active = _active_lines(source)
    raw_lines = source.splitlines()
    active_by_line = {ln: tx for ln, tx in active}
    funcs = _functions(active)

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
                code_snippet=snippet.strip(),
            )
        )

    # --- P10 Rule 1: recursion + catch_unwind ---
    for name, _start, _end, _params, body in funcs:
        call = re.compile(rf"\b{re.escape(name)}\s*\(")
        for lineno, text in body[1:]:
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

    for lineno, text in active:
        if re.search(r"\bcatch_unwind\s*\(", text):
            add(
                "p10_1",
                "No complex control flow / recursion",
                "catch_unwind used as control flow",
                Severity.CRITICAL,
                lineno,
                "Use Result-based error handling; panic=abort on flight",
                text,
            )

    # --- P10 Rule 2: bounded loops ---
    for lineno, text in active:
        for pat, desc in _UNBOUNDED:
            if pat.search(text) and not _has_bound_nearby(active_by_line, lineno):
                add(
                    "p10_2",
                    "Fixed loop bounds",
                    desc,
                    Severity.CRITICAL,
                    lineno,
                    "Bound with named const MAX_*/TIMEOUT_* or .take(MAX) and an error exit",
                    text,
                )
        # for-in must show a named bound, 0..MAX_*, or .take(MAX)
        if re.search(r"\bfor\s+\w+\s+in\s+", text):
            if re.search(r"\.take\s*\(", text):
                continue
            if re.search(r"\bin\s+0\s*\.\.\s*(?:MAX_|[A-Z0-9_]+)", text):
                continue
            if _has_bound_nearby(active_by_line, lineno, span=8):
                continue
            add(
                "p10_2",
                "Fixed loop bounds",
                "for-in without visible named bound / 0..MAX_* / take(MAX)",
                Severity.MAJOR,
                lineno,
                "Use indexed while i < MAX_*, 0..MAX_*, or .take(MAX_*)",
                text,
            )

    # --- P10 Rule 3: heap / std collections ---
    for lineno, text in active:
        for pat, desc in _HEAP_PATTERNS:
            if pat.search(text):
                add(
                    "p10_3",
                    "No heap on flight paths",
                    desc,
                    Severity.CRITICAL,
                    lineno,
                    "Use [T; N], static pools; keep alloc/std collections out of flight",
                    text,
                )
        if _STD_FLIGHT.search(text) and not re.search(r"use\s+std::\s*\{?\s*sync::atomic", text):
            # allow nothing by default on flight — flag all std:: imports
            add(
                "p10_3",
                "No heap on flight paths",
                "use std::… on flight path (prefer core:: / no_std)",
                Severity.MAJOR,
                lineno,
                "Flight crates: #![no_std]; use core::; confine std to nasa_verify",
                text,
            )
        if _THREAD_SPAWN.search(text):
            add(
                "p10_3",
                "No heap on flight paths",
                "thread::spawn — dynamic task creation",
                Severity.CRITICAL,
                lineno,
                "Use static tasks created at init with fixed stacks",
                text,
            )

    # --- P10 Rule 4: ≤2 parameters ---
    for name, start, _end, params, _body in funcs:
        count = _count_params(params)
        if count > 2:
            add(
                "p10_4",
                "At most two function parameters",
                f"Function '{name}' has {count} parameters (limit 2; use a param struct)",
                Severity.MAJOR,
                start,
                "Group related inputs into a single struct / newtype",
                f"fn {name}({params[:80]})",
            )

    # Function length (style companion to R4 / checklist ≤50)
    for name, start, end, _params, _body in funcs:
        span = end - start + 1
        if span > 50:
            add(
                "p10_style_size",
                "Limit function size",
                f"Function '{name}' spans {span} lines (limit 50)",
                Severity.MAJOR,
                start,
                "Split into smaller single-responsibility functions",
            )

    # --- P10 Rule 5: indirection ---
    for lineno, text in active:
        if _RAW_MULTI.search(text):
            add(
                "p10_5",
                "Limit pointer indirection",
                "Multi-level raw pointer type/use detected",
                Severity.MAJOR,
                lineno,
                "Prefer &/&mut, values, or pool indices; quarantine raw ptrs in HAL/FFI",
                text,
            )
        if _FN_PTR.search(text) and "fn " not in text.strip()[:3]:
            # dyn Trait or fn() pointer in type position
            if re.search(r":\s*fn\s*\(|:\s*dyn\s+", text) or re.search(r"\bfn\s*\([^)]*\)\s*->", text):
                add(
                    "p10_5",
                    "Limit pointer indirection",
                    "Function pointer or dyn Trait in flight type — review for analyzability",
                    Severity.MODERATE,
                    lineno,
                    "Prefer static dispatch / enums; bound any indirect call tables",
                    text,
                )

    # Indexing
    for lineno, text in active:
        if re.search(r"#\[", text) or " =>" in text:
            continue
        stripped = re.sub(r"\[\s*[A-Za-z_][\w:]*(?:\s*<[^>]*>)?\s*;\s*[^\]]+\]", "", text)
        stripped = re.sub(r"&\s*\[[^\]]+\]", "", stripped)
        if re.search(r"\w+\s*\[\s*[^\]]+\s*\]", stripped) and not re.search(
            r"\bget\s*\(|\bget_mut\s*\(", stripped
        ):
            if re.search(r"^\s*\[", stripped):
                continue
            add(
                "p10_5",
                "Limit pointer indirection",
                "Direct indexing [] can panic — prefer get/get_mut after bounds check",
                Severity.MODERATE,
                lineno,
                "Use get()/get_mut() or prove bounds then index in a reviewed leaf",
                text,
            )

    # --- P10 Rule 6 / unsafe inventory ---
    for lineno, text in active:
        if re.search(r"\bunsafe\b", text):
            window = "\n".join(raw_lines[max(0, lineno - 4) : lineno + 2])
            if "SAFETY:" not in window and "Safety:" not in window:
                add(
                    "p10_6",
                    "Declaration / unsafe discipline",
                    "unsafe without nearby SAFETY: comment",
                    Severity.MAJOR,
                    lineno,
                    "Document invariant, soundness argument, and audit ID above unsafe",
                    text,
                )
        if _TRANSMUTE.search(text):
            add(
                "p10_6",
                "Declaration / unsafe discipline",
                "mem::transmute on flight path",
                Severity.CRITICAL,
                lineno,
                "Avoid transmute; use safe transmute alternatives or audited HAL with SAFETY",
                text,
            )
        if _MAYBE_UNINIT.search(text):
            window = "\n".join(raw_lines[max(0, lineno - 3) : lineno + 2])
            if "SAFETY:" not in window and "Safety:" not in window:
                add(
                    "p10_6",
                    "Declaration / unsafe discipline",
                    "MaybeUninit without nearby SAFETY: comment",
                    Severity.MAJOR,
                    lineno,
                    "Inventory MaybeUninit; document init protocol before assume_init",
                    text,
                )

    # --- P10 Rule 7: panics / discarded results ---
    for lineno, text in active:
        for pat, desc in _PANIC_PATTERNS:
            if pat.search(text):
                sev = (
                    Severity.CRITICAL
                    if any(k in desc for k in ("unwrap", "expect", "panic", "catch_unwind"))
                    else Severity.MAJOR
                )
                add(
                    "p10_7",
                    "Explicit total error handling",
                    desc,
                    sev,
                    lineno,
                    "Return NasaResult; handle Err explicitly; no flight panics",
                    text,
                )
        if re.search(r"let\s+_\s*=\s*[^;]+;", text) and re.search(
            r"\?|Result|Ok\(|Err\(", text
        ):
            add(
                "p10_7",
                "Explicit total error handling",
                "Discarding Result / fallible value with let _ = …",
                Severity.MAJOR,
                lineno,
                "Check the Result or cast intent via explicit map_err / ignore policy type",
                text,
            )

    # --- P10 Rule 8: macros / cfg sprawl ---
    for lineno, text in active:
        if re.search(r"^\s*macro_rules!\s*", text):
            add(
                "p10_8",
                "Limit preprocessor equivalents",
                "macro_rules! in source — macros must be reviewed boilerplate only",
                Severity.MODERATE,
                lineno,
                "Prefer const/const fn; quarantine macros and review like C preprocessor use",
                text,
            )
        if re.search(r"\binclude!\s*\(", text):
            add(
                "p10_8",
                "Limit preprocessor equivalents",
                "include! of generated/foreign code",
                Severity.MAJOR,
                lineno,
                "Keep generated code under config control and review; avoid hiding control flow",
                text,
            )
        if re.search(r"#\[cfg\s*\(", text) and re.search(
            r"feature\s*=", text
        ):
            # cfg feature inside non-bsp files is a smell when dense — flag all as minor/moderate
            add(
                "p10_8",
                "Limit preprocessor equivalents",
                "cfg(feature) gate — keep feature cfg at BSP/crate root when possible",
                Severity.MINOR,
                lineno,
                "Avoid cfg sprawl inside nasa_core logic; confine to BSP boundaries",
                text,
            )

    # --- P10 Rule 10 companions: glob imports ---
    for lineno, text in active:
        if _GLOB_IMPORT.search(text):
            add(
                "p10_10",
                "Warnings / analyzable imports",
                "Glob import (use …::*) reduces reviewability",
                Severity.MODERATE,
                lineno,
                "Import concrete names only in flight modules",
                text,
            )

    # Public flight items without rustdoc (heuristic: pub fn with no /// in previous 3 raw lines)
    for name, start, _end, _params, _body in funcs:
        # Find matching raw line for pub
        if start - 1 < len(raw_lines) and re.search(r"\bpub\b", raw_lines[start - 1]):
            prev = "\n".join(raw_lines[max(0, start - 4) : start - 1])
            if "///" not in prev and "#![" not in prev:
                add(
                    "p10_style_docs",
                    "NASA documentation discipline",
                    f"Public function '{name}' lacks rustdoc (///) immediately above",
                    Severity.MODERATE,
                    start,
                    "Document purpose, params, returns/errors, and 'does not panic'",
                )

    return report


def check_rust_file(path: Path) -> CheckReport:
    source = path.read_text(encoding="utf-8", errors="replace")
    return check_rust_source(source, str(path))
