# API and CLI Reference

## Overview

This reference describes the **current** mechanical and ML interfaces. The primary compliance API for day-to-day use is the unified runner; Cobra is the authoritative C engine; Rust/Asm use peer engines. See [`current_system_state.md`](current_system_state.md).

---

## 1. Unified runner — `tools/nasa_check.py`

### CLI

```bash
tools/nasa_check.py [OPTIONS] PATH [PATH ...]
```

| Option | Meaning |
|--------|---------|
| `--lang {c,rust,asm}` | Force language (else detect by extension) |
| `--ruleset {p10,jpl,p10_old,basic}` | Cobra ruleset for **C** (default `p10`) |
| `--also-jpl` | Also run Cobra `-f jpl` on C files |
| `--also-heuristics` | Also attach local C heuristic findings |
| `-r` / `--recursive` | Recurse directories for checkable files |
| `--json` | Emit JSON list of reports |
| `--strict` | Exit `1` on any finding (including minor) |

Exit codes: `0` ok (no moderate+ unless `--strict`), `1` findings, `2` usage/path errors.

### Python API

```python
from pathlib import Path
from tools.nasa_check import check_path, check_many, detect_language

report = check_path(Path("flight.c"))
print(report.score(), report.ok, report.engine)
print(report.to_dict())
print(report.text())

reports = check_many([Path("a.rs"), Path("b.S")])
```

`CheckReport` / `Finding` live in `tools/checkers/common.py`.

---

## 2. Cobra wrappers

### `tools/setup_cobra.sh`

Builds `cobra` + `scope_check`, copies to `third_party/cobra_bin/`.

### `tools/cobra_check.py`

```bash
tools/cobra_check.py --ruleset p10 file.c
tools/cobra_check.py --ruleset jpl --json-summary file.c
```

### `tools/checkers/c_cobra.py`

```python
from pathlib import Path
from tools.checkers.c_cobra import check_c_file

report = check_c_file(Path("file.c"), ruleset="p10", also_jpl=True)
```

Parses Cobra detail files (`_P10_.txt` / `_JPL_.txt`) into one finding per hit block.

---

## 3. Peer engines

### Rust — `tools/checkers/rust_p10.py`

```python
from pathlib import Path
from tools.checkers.rust_p10 import check_rust_file, check_rust_source

report = check_rust_file(Path("core.rs"))
```

Emphasizes recursion, unbounded loops, heap, panics, undocumented `unsafe`, large functions, risky indexing.

### Assembly — `tools/checkers/asm_p10.py`

```python
from pathlib import Path
from tools.checkers.asm_p10 import check_asm_file, check_asm_source

report = check_asm_file(Path("boot.S"))
```

Emphasizes headers, tight polls, indirect branches, heap symbols, SMC smells.

---

## 4. Local C heuristics — `tools/compliance_checker.py`

Secondary to Cobra. Useful for ML labeling and environments without Cobra built.

### CLI

```bash
python3 tools/compliance_checker.py --code-file sample.c
python3 tools/compliance_checker.py --code-string 'int main(void){return 0;}' --json
```

### Python API

```python
from tools.compliance_checker import NASAComplianceChecker

checker = NASAComplianceChecker()
checker.load_code(source)
violations = checker.check_all_rules()
score = checker.calculate_compliance_score()
level = checker.get_compliance_level()
print(checker.generate_report())
```

Features: comment/string neutralization, function/loop extraction, Power of 10–oriented heuristics plus style gates.

---

## 5. Static analysis integration — `tools/static_analysis_integration.py`

```bash
python3 tools/static_analysis_integration.py --file sample.c
python3 tools/static_analysis_integration.py --file sample.c --json --output out.json
```

```python
from tools.static_analysis_integration import StaticAnalysisIntegrator

integ = StaticAnalysisIntegrator({})
results = integ.run_all_tools("sample.c")
print(integ.generate_compliance_report(results))
```

Available tools are probed at init (Cobra, cppcheck, clang-tidy, splint, flawfinder). Parsers use ElementTree XML / structured text / CSV — not HTML scrapes.

---

## 6. ML path

### Shared model — `ml_models/compliance_model.py`

`ComplianceClassifier` — CodeBERT-based classification + regression head. Imported by train and evaluate.

### Train — `ml_models/train_compliance_model.py`

```bash
cd ml_models
python3 train_compliance_model.py --data-dir ../training_data --model-type both
```

Typical artifacts: `random_forest_model.joblib`, `neural_network_model.pt` (`state_dict`).

### Evaluate — `ml_models/evaluate_compliance.py`

```bash
python3 evaluate_compliance.py --code-file ../tools/fixtures/bad_flight.c
```

Behavior:

- Instantiates `NASAComplianceChecker` as source of truth for violations/score
- Optional RF only if trusted-model load allowed
- Torch: `weights_only=True` when supported

ML output fields are advisory (`ml_score`, `ml_level`) beside checker results.

---

## 7. Tests

```bash
python3 tools/test_compliance_system.py
```

Covers heuristic C cases, static-analysis parser units, and unified C/Rust/Asm fixture routing.

---

## 8. Shared report schema (JSON)

```json
{
  "language": "rust",
  "path": "core.rs",
  "engine": "tools.checkers.rust_p10 (NASA-aligned peer; not Cobra)",
  "ok": false,
  "score": 25,
  "finding_count": 3,
  "findings": [
    {
      "language": "rust",
      "rule_id": "p10_1",
      "rule_name": "No complex control flow / recursion",
      "description": "Recursive call to 'factorial' detected",
      "severity": "critical",
      "line_number": 7,
      "suggestion": "Replace recursion with an iterative, bounded algorithm",
      "engine": "...",
      "code_snippet": "n * factorial(n - 1)"
    }
  ],
  "notes": ["Cobra has no Rust P10 library; ..."],
  "cobra_detail_file": null
}
```

Severities: `minor` | `moderate` | `major` | `critical`.  
`ok` is false if any moderate/major/critical finding exists.

---

## Related

- [`deployment_guide.md`](deployment_guide.md)
- [`current_system_state.md`](current_system_state.md)
- [`../tools/README.rst`](../tools/README.rst)
- [`../third_party/README.rst`](../third_party/README.rst)
