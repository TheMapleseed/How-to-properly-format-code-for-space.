#!/usr/bin/env python3
"""
Run the NASA/JPL-origin Cobra analyzer with Power of 10 or JPL rule libraries.

This is the authoritative mechanical checker for P10/JPL pattern rules in this
repository. The Python heuristics in compliance_checker.py are a convenience
layer for ML/training — not a substitute for Cobra.

Upstream: https://github.com/nimble-code/Cobra
(Original v1 developed at NASA/JPL; current releases by Gerard Holzmann /
Nimble Research under the same license.)
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent
COBRA_SRC = REPO_ROOT / "third_party" / "cobra"
COBRA_BIN_DIR = REPO_ROOT / "third_party" / "cobra_bin"
RULESETS = ("p10", "jpl", "p10_old", "basic", "misra2012", "cwe")


def _resolve_cobra() -> Path:
    candidates = [
        COBRA_BIN_DIR / "cobra",
        COBRA_SRC / "src" / "cobra",
        Path(shutil.which("cobra") or ""),
    ]
    for path in candidates:
        if path and path.is_file() and os.access(path, os.X_OK):
            return path
    raise FileNotFoundError(
        "Cobra binary not found. Run: tools/setup_cobra.sh\n"
        f"Expected at {COBRA_BIN_DIR / 'cobra'} or {COBRA_SRC / 'src' / 'cobra'}"
    )


def _env_for_cobra() -> dict:
    env = os.environ.copy()
    rules = COBRA_SRC / "rules"
    if not rules.is_dir():
        raise FileNotFoundError(
            f"Cobra rules missing at {rules}. "
            "Run: git submodule update --init third_party/cobra"
        )
    env["C_BASE"] = str(rules)
    # Prefer local helpers (scope_check) over anything else on PATH.
    path_parts = [str(COBRA_BIN_DIR), str(COBRA_SRC / "src_app"), env.get("PATH", "")]
    env["PATH"] = os.pathsep.join(p for p in path_parts if p)
    return env


def run_cobra(
    files: Sequence[Path],
    *,
    ruleset: str = "p10",
    cpp: bool = False,
    extra_args: Sequence[str] | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess:
    if ruleset not in RULESETS:
        raise ValueError(f"Unsupported ruleset '{ruleset}'. Choose from: {', '.join(RULESETS)}")
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        raise FileNotFoundError(f"Input file(s) not found: {', '.join(missing)}")

    cobra = _resolve_cobra()
    cmd: List[str] = [str(cobra), "-terse", "-f", ruleset]
    if cpp:
        cmd.append("-cpp")
    if extra_args:
        cmd.extend(extra_args)
    cmd.extend(str(f) for f in files)

    return subprocess.run(
        cmd,
        cwd=str(Path.cwd()),
        env=_env_for_cobra(),
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Cobra Power of 10 / JPL compliance checks (NASA/JPL-origin tool)."
    )
    parser.add_argument(
        "files",
        nargs="+",
        type=Path,
        help="C source files to check",
    )
    parser.add_argument(
        "--ruleset",
        default="p10",
        choices=RULESETS,
        help="Cobra rule library (default: p10)",
    )
    parser.add_argument(
        "--cpp",
        action="store_true",
        help="Enable C preprocessor (-cpp)",
    )
    parser.add_argument(
        "--json-summary",
        action="store_true",
        help="Emit a minimal JSON summary after Cobra's text report",
    )
    args = parser.parse_args()

    try:
        proc = run_cobra(args.files, ruleset=args.ruleset, cpp=args.cpp)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except subprocess.TimeoutExpired:
        print("error: cobra timed out", file=sys.stderr)
        return 3

    # Cobra writes findings to stdout; diagnostics may appear on stderr.
    if proc.stdout:
        print(proc.stdout, end="" if proc.stdout.endswith("\n") else "\n")
    if proc.stderr:
        # Filter known non-fatal noise when helpers are present.
        for line in proc.stderr.splitlines():
            if line.strip():
                print(line, file=sys.stderr)

    detail = Path.cwd() / ("_P10_.txt" if args.ruleset.startswith("p10") else f"_{args.ruleset.upper()}_.txt")
    # JPL uses _JPL_.txt
    if args.ruleset == "jpl":
        detail = Path.cwd() / "_JPL_.txt"
    elif args.ruleset == "p10" or args.ruleset == "p10_old":
        detail = Path.cwd() / "_P10_.txt"

    finding_lines = 0
    if detail.is_file():
        text = detail.read_text(encoding="utf-8", errors="replace")
        finding_lines = sum(1 for line in text.splitlines() if line.strip().startswith("==="))
        print(f"\nDetailed findings: {detail} ({finding_lines} rule section(s))", file=sys.stderr)

    if args.json_summary:
        import json

        print(
            json.dumps(
                {
                    "tool": "cobra",
                    "origin": "NASA/JPL (v1) / Nimble Research (current)",
                    "ruleset": args.ruleset,
                    "files": [str(f) for f in args.files],
                    "returncode": proc.returncode,
                    "detail_file": str(detail) if detail.is_file() else None,
                    "rule_sections": finding_lines,
                },
                indent=2,
            )
        )

    # Cobra often returns 0 even with findings; treat detail file as signal.
    if detail.is_file() and detail.stat().st_size > 0:
        return 1
    return 0 if proc.returncode == 0 else proc.returncode


if __name__ == "__main__":
    sys.exit(main())
