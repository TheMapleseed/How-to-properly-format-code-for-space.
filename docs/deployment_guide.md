# Deployment and Operations Guide

## Overview

This guide covers deploying and operating the **NASA-aligned compliance pack**: the C / Rust / Asm standards trees, the unified checker (`tools/nasa_check.py`), Cobra (NASA/JPL-origin C analyzer), and the optional ML train/eval path.

For a full “what is true now” narrative, see [`current_system_state.md`](current_system_state.md).

## System architecture

```
                    ┌─────────────────────────┐
                    │   tools/nasa_check.py   │
                    │   (unified entry)       │
                    └───────────┬─────────────┘
              ┌─────────────────┼─────────────────┐
              ▼                 ▼                 ▼
        Cobra (C)         rust_p10 peer      asm_p10 peer
     third_party/cobra    checkers/rust_p10  checkers/asm_p10
              │
              ▼
     optional heuristics / static analysis / ML evaluate
```

| Component | Purpose |
|-----------|---------|
| `C/`, `rust/`, `asm/` | Peer standards (human + checklist) |
| `tools/nasa_check.py` | Mechanical multi-language checks |
| `third_party/cobra` | Authoritative C P10/JPL engine |
| `tools/compliance_checker.py` | Local C heuristics (ML convenience) |
| `ml_models/` | Optional models; checker-first evaluation |
| `training_data/` | Labeled **C** examples |

## Prerequisites

- **OS:** macOS or Linux (Cobra build scripts cover Darwin/Linux)
- **Python:** 3.10+ recommended (3.8+ may work for tools-only)
- **Build tools (for Cobra):** `cc`/`clang`/`gcc`, `make`, `yacc`/`bison`
- **Git:** submodule support for `third_party/cobra`
- **Optional ML:** see `ml_models/requirements.txt` (PyTorch, transformers, …)
- **Optional static analysis:** cppcheck, clang-tidy, splint, flawfinder on `PATH`

## Installation

### 1. Clone and submodules

```bash
git clone <repository-url>
cd nasaC
git submodule update --init --recursive third_party/cobra
```

### 2. Build Cobra (required for authoritative C checks)

```bash
tools/setup_cobra.sh
# installs binaries under third_party/cobra_bin/
```

Verify:

```bash
tools/cobra_check.py --ruleset p10 tools/fixtures/bad_flight.c
tools/nasa_check.py tools/fixtures/bad_flight.c tools/fixtures/bad_flight.rs tools/fixtures/bad_leaf.S
```

### 3. Python environments

**Tools only (recommended for CI gates):**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r tools/requirements.txt
python3 tools/test_compliance_system.py
```

**ML path (optional):**

```bash
pip install -r ml_models/requirements.txt
python3 -c "import torch; print('ok')"
```

## Day-to-day usage

### Multi-language compliance (primary)

```bash
# Single files
tools/nasa_check.py flight.c leaf.S core.rs

# Tree
tools/nasa_check.py -r src/

# Cobra + JPL for C; JSON for CI parsers
tools/nasa_check.py --also-jpl --json src/main.c

# Exit 1 on any finding including minor
tools/nasa_check.py --strict path/to/file.rs
```

Language is detected by extension (`.c`/`.h` → Cobra; `.rs` → Rust peer; `.S`/`.s`/`.asm` → Asm peer). Override with `--lang`.

### Cobra only

```bash
tools/cobra_check.py --ruleset p10 path/to/file.c
tools/cobra_check.py --ruleset jpl path/to/file.c
```

Detail dumps may appear as `_P10_.txt` / `_JPL_.txt` in the working directory (gitignored).

### Local C heuristics (secondary)

```bash
python3 tools/compliance_checker.py --code-file sample.c --json
```

Use for ML labeling and quick feedback. Do **not** treat as a replacement for Cobra in assurance arguments.

### Static analysis aggregation

```bash
python3 tools/static_analysis_integration.py --file sample.c
python3 tools/static_analysis_integration.py --file sample.c --json
```

Runs whichever of Cobra / cppcheck / clang-tidy / splint / flawfinder are available; missing tools yield empty results (no fabricated findings).

### ML evaluate / train (optional)

```bash
cd ml_models
python3 evaluate_compliance.py --code-file ../tools/fixtures/bad_flight.c
python3 train_compliance_model.py --data-dir ../training_data --model-type traditional
```

Evaluator uses the shared deterministic checker first. Joblib models require an explicit trusted-model flag; torch loads prefer `weights_only=True`.

## CI recommendations

1. `git submodule update --init --recursive`
2. `tools/setup_cobra.sh` (cache `third_party/cobra_bin` if useful)
3. `python3 tools/test_compliance_system.py`
4. `tools/nasa_check.py -r <flight_sources> --strict` (or fail on `not ok`)
5. Optional: language CI (`cargo clippy`, `cargo fmt --check`) per `rust/toolchain.md`
6. Optional: assembler warning-as-error + listings per `asm/toolchain.md`

## Configuration notes

- Cobra rules: `C_BASE` → `third_party/cobra/rules` (set by wrappers)
- Training config: `ml_models/training_config.json`
- Do not commit `third_party/cobra_bin/`, `*.pt`, `*.joblib`, or `_P10_.txt` / `_JPL_.txt`

## Production / API serving

If you expose evaluation over HTTP, keep **Cobra/peer findings** as the compliance signal and treat ML scores as advisory. Prefer invoking `tools/nasa_check.py` (or `tools.nasa_check.check_path`) for multi-language inputs; use `evaluate_compliance.py` only for C + optional models.

Example shape (illustrative):

```python
from pathlib import Path
from tools.nasa_check import check_path

report = check_path(Path("flight.c"))
assert report.ok  # or serialize report.to_dict()
```

## Troubleshooting

| Symptom | Action |
|---------|--------|
| `Cobra binary not found` | Run `tools/setup_cobra.sh` |
| `scope_check: command not found` | Setup script builds it into `cobra_bin`; ensure PATH via wrapper |
| macOS build fails on `-Wformat-truncation` | Use `setup_cobra.sh` (sets Apple-safe `CFLAGS`) |
| Rust/Asm “not checked by Cobra” | Expected — use `nasa_check.py` peer engines |
| ML joblib skipped | Pass trusted-model opt-in only for artifacts you built |
| False “100% NASA certified” claims | See honesty gates in `current_system_state.md` |

## Related documents

- [`current_system_state.md`](current_system_state.md)
- [`api_reference.md`](api_reference.md)
- [`../tools/README.rst`](../tools/README.rst)
- [`../third_party/README.rst`](../third_party/README.rst)
- [`../README.rst`](../README.rst)
