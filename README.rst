NASA Code Compliance — Repository Guide
=========================================

**Status:** Active **triple** corpus — mature NASA **C** rule set, peer
**NASA-aligned Rust** standard, and peer **NASA-aligned Assembly** standard —
indexed for GitHub via reStructuredText.

This repository is a training and reference pack for safety-critical coding
practice in the spirit of NASA / JPL guidance (Power of 10, Flight Dynamics
style, MISRA-oriented analyzability, and related flight-software concerns). It
supports:

* Machine-learning training on **labeled C** compliance examples
* Human review and tooling against the **C** rule corpus in ``c-rules/``
* A **peer** Rust standard in ``rust/`` that preserves the same safety *intent*
* A **peer** Assembly standard in ``asm/`` for boot/ISR/leaf code that must
  still obey Power of 10 bounds, static memory, and reviewable style

Navigation uses ``README.rst`` indexes in each major directory so every
``.md``, ``.txt``, and related artifact is reachable from GitHub’s document
renderer.

Quick links
-----------

**Section indexes**

* `c-rules/README.rst <c-rules/README.rst>`_ — NASA C rules (17 guides)
* `rust/README.rst <rust/README.rst>`_ — NASA-aligned Rust standard
* `asm/README.rst <asm/README.rst>`_ — NASA-aligned Assembly standard
* `docs/README.rst <docs/README.rst>`_ — Deployment, API, coverage
* `training_data/README.rst <training_data/README.rst>`_ — Labeled C examples
* `tools/README.rst <tools/README.rst>`_ — Checkers and generators
* `ml_models/README.rst <ml_models/README.rst>`_ — Train / evaluate scripts

**Most-used entry documents**

* C: `Power of 10 <c-rules/power_of_10.md>`_ ·
  `Style guide <c-rules/style_guide.md>`_ ·
  `Compliance checklist <c-rules/compliance_checklist.md>`_
* Rust: `Architecture <rust/architecture.md>`_ ·
  `Style & formatting <rust/style_formatting.md>`_ ·
  `C→Rust mapping <rust/c_to_rust_mapping.md>`_ ·
  `Review gaps <rust/review_gaps.md>`_
* Asm: `Architecture <asm/architecture.md>`_ ·
  `Style & formatting <asm/style_formatting.md>`_ ·
  `C→Asm mapping <asm/c_to_asm_mapping.md>`_ ·
  `Checklist <asm/compliance_checklist.md>`_
* Ops: `Deployment guide <docs/deployment_guide.md>`_ ·
  `API reference <docs/api_reference.md>`_

Current repository status
-------------------------

==================== ===========================================================
Area                 State
==================== ===========================================================
C rule corpus        **Complete for this pack** — Power of 10, style, MISRA/JPL
                     alignment, memory/arch, errors, RT, commands, resources,
                     concurrency, testing, compilers, aerospace env, industry
                     standards (`c-rules/README.rst <c-rules/README.rst>`_)
C training data      **Available** — 7 compliant + 4 non-compliant labeled JSON
                     examples (`training_data/README.rst <training_data/README.rst>`_)
Tooling / ML         **Available** — compliance checker, data generator, static
                     analysis hooks, train/eval scripts
Docs                 **Available** — deployment, API, benchmarks, coverage notes
Rust peer standard   **Established** — architecture, style/writing, readability,
                     toolchain, testing, mapping, checklist; accuracy pass done
                     (`rust/README.rst <rust/README.rst>`_)
Rust depth vs C      **Partial** — see `rust/review_gaps.md <rust/review_gaps.md>`_
Asm peer standard    **Established** — architecture, style/writing, C→asm map,
                     toolchain, checklist for boot/ISR/leaf fitment to NASA C
                     intent (`asm/README.rst <asm/README.rst>`_)
Asm training data    **Not yet** — no labeled asm examples under ``training_data/``
Doc navigation       **RST-indexed** — root + per-tree ``README.rst`` catalogs
==================== ===========================================================

What “done” means here: the C corpus and ML path are usable end-to-end; Rust and
Assembly are first-class **peer** standards that inherit NASA C safety intent,
with documented limits—not claims of full DO-178C or tool-qualification credit
by language choice alone.

Repository layout
-----------------

::

    nasaC/
    ├── README.rst              # Master index (this file)
    ├── c-rules/                # NASA C standards + README.rst
    ├── rust/                   # NASA-aligned Rust standard + README.rst
    ├── asm/                    # NASA-aligned Assembly standard + README.rst
    ├── docs/                   # Project documentation + README.rst
    ├── training_data/          # Labeled C examples + README.rst
    ├── tools/                  # Utilities + README.rst
    └── ml_models/              # Training / evaluation + README.rst

``c-rules/``, ``rust/``, and ``asm/`` are **siblings**. Neither Rust nor Assembly
is nested under ``c-rules/``.

Getting started
---------------

1. **C standards** — `c-rules/README.rst <c-rules/README.rst>`_, then
   `power_of_10.md <c-rules/power_of_10.md>`_ and
   `style_guide.md <c-rules/style_guide.md>`_.
2. **Rust (same safety intent)** — `rust/README.rst <rust/README.rst>`_, then
   `architecture.md <rust/architecture.md>`_ and
   `style_formatting.md <rust/style_formatting.md>`_.
3. **Assembly (boot/ISR/leaves)** — `asm/README.rst <asm/README.rst>`_, then
   `architecture.md <asm/architecture.md>`_ and
   `style_formatting.md <asm/style_formatting.md>`_. Prefer C/Rust for
   application logic; keep asm minimal.
4. **Examples** — `training_data/README.rst <training_data/README.rst>`_.
5. **Automation** — `tools/README.rst <tools/README.rst>`_ and
   `ml_models/README.rst <ml_models/README.rst>`_.
6. **Deploy / API** — `docs/README.rst <docs/README.rst>`_.

Catalog — NASA C rules (``c-rules/``)
----------------------------------

Full index: `c-rules/README.rst <c-rules/README.rst>`_

* `power_of_10.md <c-rules/power_of_10.md>`_ — Power of 10
* `style_guide.md <c-rules/style_guide.md>`_ — Flight Dynamics style
* `compliance_checklist.md <c-rules/compliance_checklist.md>`_ — C audit checklist
* `misra_c_guidelines.md <c-rules/misra_c_guidelines.md>`_ — MISRA C alignment
* `jpl_coding_standards.md <c-rules/jpl_coding_standards.md>`_ — JPL standards
* `architecture_memory_guidelines.md <c-rules/architecture_memory_guidelines.md>`_
* `error_handling_guidelines.md <c-rules/error_handling_guidelines.md>`_
* `real_time_timing_guidelines.md <c-rules/real_time_timing_guidelines.md>`_
* `testing_verification_guidelines.md <c-rules/testing_verification_guidelines.md>`_
* `command_control_guidelines.md <c-rules/command_control_guidelines.md>`_
* `resource_management_guidelines.md <c-rules/resource_management_guidelines.md>`_
* `enhanced_testing_verification.md <c-rules/enhanced_testing_verification.md>`_
* `concurrency_thread_safety.md <c-rules/concurrency_thread_safety.md>`_
* `enhanced_code_readability.md <c-rules/enhanced_code_readability.md>`_
* `compiler_specific_guidelines.md <c-rules/compiler_specific_guidelines.md>`_
* `aerospace_environmental_guidelines.md <c-rules/aerospace_environmental_guidelines.md>`_
* `industry_standards_integration.md <c-rules/industry_standards_integration.md>`_

Catalog — NASA-aligned Rust (``rust/``)
--------------------------------------

Full index: `rust/README.rst <rust/README.rst>`_

* `architecture.md <rust/architecture.md>`_
* `style_formatting.md <rust/style_formatting.md>`_
* `readability.md <rust/readability.md>`_
* `toolchain.md <rust/toolchain.md>`_
* `testing.md <rust/testing.md>`_
* `c_to_rust_mapping.md <rust/c_to_rust_mapping.md>`_
* `compliance_checklist.md <rust/compliance_checklist.md>`_
* `review_gaps.md <rust/review_gaps.md>`_

Catalog — NASA-aligned Assembly (``asm/``)
-----------------------------------------

Full index: `asm/README.rst <asm/README.rst>`_

* `architecture.md <asm/architecture.md>`_ — Roles, Power of 10, stack/ISR/ABI
* `style_formatting.md <asm/style_formatting.md>`_ — Headers, naming, layout
* `c_to_asm_mapping.md <asm/c_to_asm_mapping.md>`_ — C rule/style → asm form
* `toolchain.md <asm/toolchain.md>`_ — Assembler pins, listings, mixed builds
* `compliance_checklist.md <asm/compliance_checklist.md>`_ — Asm audit checklist

Catalog — documentation (``docs/``)
-----------------------------------

Full index: `docs/README.rst <docs/README.rst>`_

* `deployment_guide.md <docs/deployment_guide.md>`_
* `api_reference.md <docs/api_reference.md>`_
* `performance_benchmarks.md <docs/performance_benchmarks.md>`_
* `code_pattern_coverage.md <docs/code_pattern_coverage.md>`_
* `comprehensive_coverage_summary.md <docs/comprehensive_coverage_summary.md>`_
* `final_completion_verification.md <docs/final_completion_verification.md>`_

Catalog — training data (``training_data/``)
-------------------------------------------

Full index: `training_data/README.rst <training_data/README.rst>`_

* `dataset_metadata.json <training_data/dataset_metadata.json>`_
* Compliant examples under
  `compliant_examples/ <training_data/compliant_examples/example_001.json>`_
* Non-compliant examples under
  `non_compliant_examples/ <training_data/non_compliant_examples/example_001.json>`_

Catalog — tools (``tools/``)
----------------------------

Full index: `tools/README.rst <tools/README.rst>`_

* `requirements.txt <tools/requirements.txt>`_
* `compliance_checker.py <tools/compliance_checker.py>`_
* `generate_training_data.py <tools/generate_training_data.py>`_
* `test_compliance_system.py <tools/test_compliance_system.py>`_
* `static_analysis_integration.py <tools/static_analysis_integration.py>`_

Catalog — ML models (``ml_models/``)
-----------------------------------

Full index: `ml_models/README.rst <ml_models/README.rst>`_

* `requirements.txt <ml_models/requirements.txt>`_
* `training_config.json <ml_models/training_config.json>`_
* `train_compliance_model.py <ml_models/train_compliance_model.py>`_
* `evaluate_compliance.py <ml_models/evaluate_compliance.py>`_

Design principles (short)
-------------------------

* **Safety intent over syntax** — Rust and Assembly duplicate NASA C
  *properties* (bounds, static memory, explicit faults, reviewable style).
* **Peers, not nesting** — ``c-rules/``, ``rust/``, and ``asm/`` on equal footing.
* **Right layer** — application logic in C/Rust; asm only for boot, vectors,
  barriers, ISR glue, and justified leaves.
* **Honest gaps** — Rust backlog in `review_gaps.md <rust/review_gaps.md>`_;
  asm training samples not yet in ``training_data/``.
* **RST as the map** — Markdown/TXT hold detail; ``README.rst`` files are the
  cross-linked table of contents for GitHub.

License and standards note
--------------------------

Educational and research use. NASA / JPL practices referenced here are treated
as publicly described engineering guidance. This pack does **not** by itself
constitute DO-178C, MISRA, or tool-qualification approval.
