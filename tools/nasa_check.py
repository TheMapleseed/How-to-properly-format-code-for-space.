#!/usr/bin/env python3
"""
Unified NASA-aligned compliance runner for C, Rust, and Assembly.

Routing
-------
* **C / C headers** → Cobra (`-f p10` / optional `-f jpl`) — NASA/JPL-origin
* **Rust (``.rs``)** → peer Power of 10 intent checker (``tools.checkers.rust_p10``)
* **Assembly (``.S`` / ``.s`` / ``.asm``)** → peer checker (``tools.checkers.asm_p10``)

Cobra does not provide Rust or Asm P10 libraries; peer engines encode the same
safety intent documented under ``rust/`` and ``asm/``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.checkers.asm_p10 import check_asm_file  # noqa: E402
from tools.checkers.c_cobra import check_c_file  # noqa: E402
from tools.checkers.common import CheckReport  # noqa: E402
from tools.checkers.rust_p10 import check_rust_file  # noqa: E402

C_EXTS = {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh"}
RUST_EXTS = {".rs"}
ASM_EXTS = {".s", ".S", ".asm", ".nasm", ".inc"}


def detect_language(path: Path, override: Optional[str] = None) -> str:
    if override:
        return override.lower()
    ext = path.suffix
    # .S vs .s both assembly; Path.suffix keeps case on some systems
    if ext in ASM_EXTS or path.suffix.lower() in {".s", ".asm", ".nasm", ".inc"}:
        # Disambiguate: .S/.s are asm; never treat as C
        if ext in C_EXTS:
            return "c"
        return "asm"
    if ext.lower() in {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh"}:
        return "c"
    if ext in RUST_EXTS:
        return "rust"
    raise ValueError(
        f"Cannot detect language for {path}. Use --lang c|rust|asm "
        f"(supported: C {sorted(C_EXTS)}, Rust {sorted(RUST_EXTS)}, Asm {sorted(ASM_EXTS)})"
    )


def check_path(
    path: Path,
    *,
    lang: Optional[str] = None,
    ruleset: str = "p10",
    also_jpl: bool = False,
    also_heuristics: bool = False,
) -> CheckReport:
    if not path.is_file():
        raise FileNotFoundError(path)
    language = detect_language(path, lang)
    if language == "c":
        return check_c_file(
            path,
            ruleset=ruleset,
            also_jpl=also_jpl,
            also_heuristics=also_heuristics,
        )
    if language == "rust":
        return check_rust_file(path)
    if language == "asm":
        return check_asm_file(path)
    raise ValueError(f"Unsupported language: {language}")


def check_many(
    paths: Sequence[Path],
    **kwargs,
) -> List[CheckReport]:
    return [check_path(p, **kwargs) for p in paths]


def _iter_files(roots: Iterable[Path], recursive: bool) -> List[Path]:
    files: List[Path] = []
    for root in roots:
        if root.is_file():
            files.append(root)
            continue
        if not root.is_dir():
            raise FileNotFoundError(root)
        pattern_iter = root.rglob("*") if recursive else root.glob("*")
        for path in pattern_iter:
            if not path.is_file():
                continue
            try:
                detect_language(path)
            except ValueError:
                continue
            files.append(path)
    return sorted(files)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="NASA-aligned compliance check for C (Cobra), Rust, and Assembly",
    )
    parser.add_argument("paths", nargs="+", type=Path, help="Files or directories")
    parser.add_argument(
        "--lang",
        choices=("c", "rust", "asm"),
        help="Force language (otherwise detect by extension)",
    )
    parser.add_argument(
        "--ruleset",
        default="p10",
        choices=("p10", "jpl", "p10_old", "basic"),
        help="Cobra ruleset for C files (default: p10)",
    )
    parser.add_argument(
        "--also-jpl",
        action="store_true",
        help="For C, also run Cobra -f jpl",
    )
    parser.add_argument(
        "--also-heuristics",
        action="store_true",
        help="For C, also include local Python heuristic findings",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Recurse into directories",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON report",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 on any finding (including minor)",
    )
    args = parser.parse_args()

    try:
        files = _iter_files(args.paths, args.recursive)
    except FileNotFoundError as exc:
        print(f"error: path not found: {exc}", file=sys.stderr)
        return 2
    if not files:
        print("error: no checkable C/Rust/Asm files found", file=sys.stderr)
        return 2

    reports = check_many(
        files,
        lang=args.lang,
        ruleset=args.ruleset,
        also_jpl=args.also_jpl,
        also_heuristics=args.also_heuristics,
    )

    if args.json:
        print(json.dumps([r.to_dict() for r in reports], indent=2))
    else:
        for report in reports:
            print("=" * 60)
            print(report.text())

    if args.strict:
        bad = any(r.findings for r in reports)
    else:
        bad = any(not r.ok for r in reports)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
