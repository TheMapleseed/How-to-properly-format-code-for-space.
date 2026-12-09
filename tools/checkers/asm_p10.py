"""
NASA-aligned Assembly Power of 10 compliance checker.

Forces the same *shapes* as C/power_of_10.md via asm/power_of_10.md and
asm/c_to_asm_mapping.md. Cobra has no Asm P10 library — this peer engine is
the mechanical gate for flight assembly in this repository.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

from .common import CheckReport, Finding, Severity

_COMMENT_LINE = re.compile(r"^\s*([;#]|//|@)")
_INLINE_COMMENT = re.compile(r"([;#]|//|@).*$")

_TIGHT_LOOP = [
    re.compile(r"\bb\s+\.\s*$", re.I),
    re.compile(r"\bb(?:eq|ne|cs|cc|hs|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)?\s+\.\s*$", re.I),
    re.compile(r"\bb(?:eq|ne|cs|cc|hs|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)?\s+\d+b\b", re.I),
    re.compile(r"\bjmp\s+\$\s*$", re.I),
    re.compile(r"\bjmp\s+\.\s*$", re.I),
    re.compile(r"\bj\s+\d+b\b", re.I),
    re.compile(r"\bbne\s+\d+b\b", re.I),
]

# Indirect control transfer (exclude normal returns: bx lr, jr ra, ret)
_INDIRECT_JUMP = [
    re.compile(r"\bbr\s+x\d+\b", re.I),  # AArch64 — not blr (calls)
    re.compile(r"\bbx\s+r\d+\b", re.I),  # ARM — not bx lr
    re.compile(r"\bjmp\s+\*", re.I),
    re.compile(r"\bjr\s+(?!ra\b)(?!x0\b)\w+", re.I),
    re.compile(r"\bbrx\s+", re.I),
]

_HEAP = [
    re.compile(r"\b(malloc|free|sbrk|brk|realloc|calloc)\b", re.I),
]

_SELF_MOD = [
    re.compile(r"\b(str|strb|strh|stp)\b.*\bpc\b", re.I),
    re.compile(r"\b(mov|msr)\b.*\bpc\b", re.I),
]

_INDEXED_LOAD = re.compile(
    r"\b(ldr|ldrb|ldrh|ldrd|str|strb|strh)\b.*\[\s*\w+\s*,\s*\w+",
    re.I,
)
_BOUND_CMP = re.compile(
    r"\b(cmp|cmn|tst|subs)\b|\bMAX_[A-Z0-9_]+\b|\bN_[A-Z0-9_]+\b|\b_LEN\b|\b_SIZE\b",
    re.I,
)
_MACRO_DEF = re.compile(r"^\s*\.macro\b", re.I)
_IFDEF = re.compile(r"^\s*#\s*if(n?def)?\b")
_GLOBAL = re.compile(r"^\s*\.global\s+([A-Za-z_][\w.]*)", re.I)
_LABEL = re.compile(r"^([A-Za-z_][\w.]*)\s*:")
_LOCAL_LABEL = re.compile(r"^(\d+)\s*:|^\.L\w+")
_RETURN = re.compile(r"\b(bx\s+lr|ret|jr\s+ra)\b", re.I)
_CALL = re.compile(r"\b(bl|blx|call|jal)\s+([A-Za-z_][\w.]*)", re.I)
_PUSH_MANY = re.compile(r"\b(push|stmfd|stp)\b.*\{[^}]*,[^}]*,[^}]*,[^}]*\}", re.I)


def _active_lines(source: str) -> List[Tuple[int, str, str]]:
    out: List[Tuple[int, str, str]] = []
    for idx, raw in enumerate(source.splitlines(), 1):
        if _COMMENT_LINE.match(raw):
            continue
        code = _INLINE_COMMENT.sub("", raw).rstrip()
        if code.strip():
            out.append((idx, code, raw))
    return out


def _window(raw_lines: List[str], lineno: int, before: int = 12, after: int = 4) -> str:
    return "\n".join(raw_lines[max(0, lineno - before) : lineno + after])


def _has_named_bound(window: str) -> bool:
    return bool(
        re.search(
            r"\bMAX_[A-Z0-9_]+\b|\bTIMEOUT_[A-Z0-9_]+\b|\b[A-Z0-9_]+_BOUND\b|"
            r"\.equ\s+MAX_|\.set\s+MAX_",
            window,
            re.I,
        )
    )


def _routines(active: List[Tuple[int, str, str]]) -> List[Tuple[str, int, int, List[Tuple[int, str, str]]]]:
    """Split on .global labels / non-local labels into rough routines."""
    globals_at: Dict[int, str] = {}
    for lineno, code, _ in active:
        g = _GLOBAL.match(code)
        if g:
            globals_at[lineno] = g.group(1)
    # Also treat top-level labels after .global as starts
    starts: List[Tuple[int, str]] = []
    pending_global = None
    for lineno, code, _ in active:
        g = _GLOBAL.match(code)
        if g:
            pending_global = g.group(1)
            continue
        lab = _LABEL.match(code)
        if lab and not lab.group(1).startswith(".") and not lab.group(1)[0].isdigit():
            name = lab.group(1)
            if pending_global == name or name in globals_at.values() or pending_global:
                starts.append((lineno, name))
                pending_global = None
    if not starts:
        return []
    routines = []
    for i, (start, name) in enumerate(starts):
        end = starts[i + 1][0] - 1 if i + 1 < len(starts) else active[-1][0]
        body = [row for row in active if start <= row[0] <= end]
        routines.append((name, start, end, body))
    return routines


def check_asm_source(source: str, path: str = "<memory>") -> CheckReport:
    report = CheckReport(
        language="asm",
        path=path,
        engine="tools.checkers.asm_p10 (NASA P10 Asm peer — forces C-equivalent shapes)",
        notes=[
            "Enforces asm/power_of_10.md shapes. Pair with asm/assembler_gates.md.",
            "ISA dialects vary — confirm findings on listings/maps.",
            "Cobra has no Asm P10 library; this peer is the mechanical gate for assembly.",
        ],
    )
    active = _active_lines(source)
    raw_lines = source.splitlines()
    routines = _routines(active)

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
                code_snippet=snippet.strip(),
            )
        )

    # --- Header discipline (supports R4/R6/R10 reviewability) ---
    header = "\n".join(raw_lines[:45])
    if not re.search(r"(purpose|abi|clobber|stack|bound)", header, re.I):
        add(
            "p10_6",
            "Prologue / documentation discipline",
            "Missing purpose/ABI/bounds/clobber/stack documentation in file header",
            Severity.MODERATE,
            1,
            "Add file + exported-symbol headers per asm/style_formatting.md and power_of_10.md",
        )

    # --- R1: indirect jumps ---
    for lineno, code, raw in active:
        for pat in _INDIRECT_JUMP:
            if not pat.search(code):
                continue
            # Only credit a *local* table/index bound (not an unrelated earlier cmp).
            window = _window(raw_lines, lineno, before=6, after=1)
            if re.search(
                r"\b(N_HANDLERS|HANDLER_COUNT|MAX_[A-Z0-9_]*IDX|MAX_[A-Z0-9_]*HAND|"
                r"bounds?\s*check)\b",
                window,
                re.I,
            ):
                continue
            add(
                "p10_1",
                "No unchecked computed control flow",
                "Indirect/computed branch without nearby bound/table check",
                Severity.CRITICAL,
                lineno,
                "Use a read-only handler table with an explicit unsigned index check",
                raw,
            )

    # --- R1: same-unit recursion / self-call ---
    defs: Dict[str, int] = {}
    for lineno, code, _ in active:
        m = _LABEL.match(code)
        if m and not m.group(1)[0].isdigit():
            defs[m.group(1)] = lineno
    for lineno, code, raw in active:
        m = _CALL.search(code)
        if not m:
            continue
        target = m.group(2)
        if target in defs and lineno > defs[target] and (lineno - defs[target]) < 120:
            if target.startswith((".", "L")):
                continue
            add(
                "p10_1",
                "No recursion",
                f"Call to '{target}' in same assembly unit — verify non-recursive leaf graph",
                Severity.MODERATE,
                lineno,
                "Keep asm leaves non-recursive; document max depth 1 only if mutual and justified",
                raw,
            )

    # --- R2: tight loops ---
    for lineno, code, raw in active:
        for pat in _TIGHT_LOOP:
            if not pat.search(code):
                continue
            window = _window(raw_lines, lineno, before=18, after=3)
            if _has_named_bound(window):
                continue
            add(
                "p10_2",
                "Fixed loop bounds",
                "Tight poll/back-edge without named MAX_*/TIMEOUT nearby",
                Severity.CRITICAL,
                lineno,
                "Initialize a named MAX_* counter and return an error code on expiry",
                raw,
            )

    # --- R3: heap ---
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
        if re.search(r"\bheap\b", code, re.I) and not re.search(r"\.section|\.bss", code, re.I):
            add(
                "p10_3",
                "No dynamic allocation",
                "heap symbol/name referenced outside a static section directive",
                Severity.MAJOR,
                lineno,
                "Rename or confine to documented static region; no allocator APIs",
                raw,
            )

    # --- R4: ABI arity from header ---
    for m in re.finditer(r"abi\s*:\s*(.+)", header, re.I):
        abi_line = m.group(1)
        if re.search(r"param\s*-?\s*block|struct|pointer to|≤\s*2|<=\s*2", abi_line, re.I):
            continue
        # Count input registers; ignore explicit outs / return / clobber-only notes
        if re.search(r"\b(clobber|status out|return)\b", abi_line, re.I) and not re.search(
            r"\bin\b", abi_line, re.I
        ):
            continue
        regs = re.findall(r"\b(r\d+|x\d+|a\d+)\b", abi_line, re.I)
        if len(regs) > 2:
            add(
                "p10_4",
                "At most two parameters",
                f"ABI header lists {len(regs)} registers without param-block / ≤2 form",
                Severity.MAJOR,
                1,
                "Use ≤2 scalar args or one pointer to a validated param block",
                abi_line.strip(),
            )

    # Large multi-reg push on tiny leaf can indicate too much context / app logic
    for lineno, code, raw in active:
        if _PUSH_MANY.search(code):
            add(
                "p10_4",
                "At most two parameters",
                "Wide register save list — prefer thinner leaves or C for complex frames",
                Severity.MINOR,
                lineno,
                "Keep asm frames minimal; move complex state machines to C/Rust",
                raw,
            )

    # --- R5: indexed access without nearby bound ---
    for lineno, code, raw in active:
        if not _INDEXED_LOAD.search(code):
            continue
        window = _window(raw_lines, lineno, before=8, after=1)
        if _BOUND_CMP.search(window):
            continue
        add(
            "p10_5",
            "Limit indirection / require bounds",
            "Indexed/scaled memory access without nearby compare/named length",
            Severity.MAJOR,
            lineno,
            "cmp/bhs against named MAX_*/length before indexed addressing",
            raw,
        )

    # --- R7: multiple returns with frame restores ---
    for name, start, end, body in routines:
        returns = [(ln, raw) for ln, code, raw in body if _RETURN.search(code)]
        if len(returns) <= 1:
            continue
        body_text = "\n".join(code for _ln, code, _raw in body)
        has_frame = bool(
            re.search(r"\b(push|pop|stmfd|ldmfd|stp\s+x29|ldp\s+x29|mov\s+fp)\b", body_text, re.I)
        )
        labels = [code for _ln, code, _raw in body if _LOCAL_LABEL.match(code) or _LABEL.match(code)]
        has_epilogue = any(re.search(r"(ret|done|epilogue|exit)", lab, re.I) for lab in labels)
        # Leaf with no frame may use multiple bx lr; framed routines need one epilogue.
        if not has_frame:
            continue
        if has_epilogue and len(returns) <= 2:
            continue
        add(
            "p10_7",
            "Single epilogue restore path",
            f"Routine '{name}' has {len(returns)} return sites with a frame — prefer one epilogue",
            Severity.MAJOR,
            returns[1][0],
            "Branch to one .Lret/done label that restores and returns with status in ABI reg",
            returns[1][1],
        )

    # Routine size (style companion)
    for name, start, end, body in routines:
        insnish = [
            row
            for row in body
            if not _LABEL.match(row[1])
            and not _LOCAL_LABEL.match(row[1])
            and not row[1].strip().startswith(".")
        ]
        if len(insnish) > 80:
            add(
                "p10_style_size",
                "Keep asm leaves short",
                f"Routine '{name}' has ~{len(insnish)} instruction lines (soft limit 80)",
                Severity.MAJOR,
                start,
                "Split leaves; move policy to C or NASA-aligned Rust",
            )

    # --- R8: macros / ifdef ---
    for lineno, code, raw in active:
        if _MACRO_DEF.match(code):
            add(
                "p10_8",
                "Limit preprocessor equivalents",
                ".macro definition — macros must be reviewed boilerplate only",
                Severity.MODERATE,
                lineno,
                "Prefer .equ/shared headers; quarantine macros and review like C preprocessor use",
                raw,
            )
        if _IFDEF.match(code):
            add(
                "p10_8",
                "Limit preprocessor equivalents",
                "Conditional compilation in asm leaf",
                Severity.MINOR,
                lineno,
                "Keep #ifdef forests out of leaves; confine to BSP/config headers",
                raw,
            )

    # --- SMC ---
    for lineno, code, raw in active:
        for pat in _SELF_MOD:
            if pat.search(code):
                add(
                    "p10_smc",
                    "No self-modifying code",
                    "Possible self-modifying / PC-target store pattern",
                    Severity.CRITICAL,
                    lineno,
                    "Keep code immutable; writable state belongs in data sections",
                    raw,
                )

    # Complexity: too many local labels
    local_labels = [ln for ln, code, _ in active if _LOCAL_LABEL.match(code)]
    if len(local_labels) > 40:
        add(
            "p10_1",
            "No complex control flow",
            f"High local-label count ({len(local_labels)}) — possible app logic in asm",
            Severity.MAJOR,
            local_labels[0],
            "Move policy/FDIR to C or NASA-aligned Rust; keep asm for boot/ISR/leaves",
        )

    return report


def check_asm_file(path: Path) -> CheckReport:
    source = path.read_text(encoding="utf-8", errors="replace")
    return check_asm_source(source, str(path))
