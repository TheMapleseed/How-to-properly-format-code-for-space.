NASA C Code Compliance — Repository Guide
=========================================

**Status:** Active dual corpus — mature NASA **C** rule set + peer
**NASA-aligned Rust** standard, indexed for GitHub via reStructuredText.

This repository is a training and reference pack for safety-critical coding
practice in the spirit of NASA / JPL guidance (Power of 10, Flight Dynamics
style, MISRA-oriented analyzability, and related flight-software concerns). It
supports:

* Machine-learning training on **labeled C** compliance examples
* Human review and tooling against the **C** rule corpus in ``rules/``
* A **peer** Rust standard in ``rust/`` that preserves the same safety *intent*
  (architecture, formatting/writing style, toolchain, testing)—not nested under
  the C tree

Navigation uses ``README.rst`` indexes in each major directory so every
``.md``, ``.txt``, and related artifact is reachable from GitHub’s document
renderer.

Quick links
-----------

**Section indexes**

* `rules/README.rst <rules/README.rst>`_ — NASA C rules (17 guides)
* `rust/README.rst <rust/README.rst>`_ — NASA-aligned Rust standard
* `docs/README.rst <docs/README.rst>`_ — Deployment, API, coverage
* `training_data/README.rst <training_data/README.rst>`_ — Labeled C examples
* `tools/README.rst <tools/README.rst>`_ — Checkers and generators
* `ml_models/README.rst <ml_models/README.rst>`_ — Train / evaluate scripts

**Most-used entry documents**

* C: `Power of 10 <rules/power_of_10.md>`_ ·
  `Style guide <rules/style_guide.md>`_ ·
  `Compliance checklist <rules/compliance_checklist.md>`_
* Rust: `Architecture <rust/architecture.md>`_ ·
  `Style & formatting <rust/style_formatting.md>`_ ·
  `C→Rust mapping <rust/c_to_rust_mapping.md>`_ ·
  `Review gaps <rust/review_gaps.md>`_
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
                     standards (see `rules/README.rst <rules/README.rst>`_)
C training data      **Available** — 7 compliant + 4 non-compliant labeled JSON
                     examples (`training_data/README.rst <training_data/README.rst>`_)
Tooling / ML         **Available** — compliance checker, data generator, static
                     analysis hooks, train/eval scripts
Docs                 **Available** — deployment, API, benchmarks, coverage notes
Rust peer standard   **Established** — architecture, style/writing, readability,
                     toolchain, testing, mapping, checklist; accuracy pass done
Rust depth vs C      **Partial** — strong on Power of 10 + style; thinner on
                     DO-178C evidence matrices, ISA HAL cookbooks, command
                     arm/fire detail, Rust ML samples (tracked in
                     `rust/review_gaps.md <rust/review_gaps.md>`_)
Doc navigation       **RST-indexed** — root + per-tree ``README.rst`` catalogs
==================== ===========================================================

What “done” means here: the C corpus and ML path are usable end-to-end; the Rust
tree is a first-class peer standard with known, documented gaps—not a claim of
full certification parity or literal MISRA-C-for-Rust.

Repository layout
-----------------

::

    nasaC/
    ├── README.rst              # Master index (this file)
    ├── rules/                  # NASA C standards + README.rst
    ├── rust/                   # NASA-aligned Rust standard + README.rst
    ├── docs/                   # Project documentation + README.rst
    ├── training_data/          # Labeled C examples + README.rst
    ├── tools/                  # Utilities + README.rst
    └── ml_models/              # Training / evaluation + README.rst

C and Rust are **siblings**. Rust is not nested under ``rules/``.

Getting started
---------------

1. **C standards** — open `rules/README.rst <rules/README.rst>`_, then
   `power_of_10.md <rules/power_of_10.md>`_ and
   `style_guide.md <rules/style_guide.md>`_.
2. **Rust (same safety intent)** — open `rust/README.rst <rust/README.rst>`_,
   then `architecture.md <rust/architecture.md>`_ and
   `style_formatting.md <rust/style_formatting.md>`_. Use
   `c_to_rust_mapping.md <rust/c_to_rust_mapping.md>`_ when porting or comparing.
3. **Examples** — `training_data/README.rst <training_data/README.rst>`_.
4. **Automation** — `tools/README.rst <tools/README.rst>`_ and
   `ml_models/README.rst <ml_models/README.rst>`_ (see each tree’s
   ``requirements.txt``).
5. **Deploy / API** — `docs/README.rst <docs/README.rst>`_.

Catalog — NASA C rules (``rules/``)
----------------------------------

Full index: `rules/README.rst <rules/README.rst>`_

* `power_of_10.md <rules/power_of_10.md>`_ — Power of 10
* `style_guide.md <rules/style_guide.md>`_ — Flight Dynamics style
* `compliance_checklist.md <rules/compliance_checklist.md>`_ — C audit checklist
* `misra_c_guidelines.md <rules/misra_c_guidelines.md>`_ — MISRA C alignment
* `jpl_coding_standards.md <rules/jpl_coding_standards.md>`_ — JPL standards
* `architecture_memory_guidelines.md <rules/architecture_memory_guidelines.md>`_
* `error_handling_guidelines.md <rules/error_handling_guidelines.md>`_
* `real_time_timing_guidelines.md <rules/real_time_timing_guidelines.md>`_
* `testing_verification_guidelines.md <rules/testing_verification_guidelines.md>`_
* `command_control_guidelines.md <rules/command_control_guidelines.md>`_
* `resource_management_guidelines.md <rules/resource_management_guidelines.md>`_
* `enhanced_testing_verification.md <rules/enhanced_testing_verification.md>`_
* `concurrency_thread_safety.md <rules/concurrency_thread_safety.md>`_
* `enhanced_code_readability.md <rules/enhanced_code_readability.md>`_
* `compiler_specific_guidelines.md <rules/compiler_specific_guidelines.md>`_
* `aerospace_environmental_guidelines.md <rules/aerospace_environmental_guidelines.md>`_
* `industry_standards_integration.md <rules/industry_standards_integration.md>`_

Catalog — NASA-aligned Rust (``rust/``)
--------------------------------------

Full index: `rust/README.rst <rust/README.rst>`_

* `architecture.md <rust/architecture.md>`_ — Crates, Power of 10, memory, RT, FFI
* `style_formatting.md <rust/style_formatting.md>`_ — Formatting & writing (NASA C parity)
* `readability.md <rust/readability.md>`_ — Modular design & maintainability
* `toolchain.md <rust/toolchain.md>`_ — rustc/Cargo pins, lints, qualification honesty
* `testing.md <rust/testing.md>`_ — Flight vs verify testing
* `c_to_rust_mapping.md <rust/c_to_rust_mapping.md>`_ — C rule/style → Rust form
* `compliance_checklist.md <rust/compliance_checklist.md>`_ — Rust audit checklist
* `review_gaps.md <rust/review_gaps.md>`_ — Accuracy notes & incompleteness register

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
* Compliant examples ``example_001`` … ``example_007`` under
  `compliant_examples/ <training_data/compliant_examples/example_001.json>`_
* Non-compliant examples ``example_001`` … ``example_004`` under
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

* **Safety intent over syntax** — Rust guidance duplicates NASA C *properties*
  (bounds, no flight heap, explicit faults, reviewable style), not C idioms.
* **Peers, not nesting** — ``rules/`` for C, ``rust/`` for Rust, equal footing.
* **Honest gaps** — Rust backlog and corrections live in
  `review_gaps.md <rust/review_gaps.md>`_; do not overclaim DO-178C or
  radiation hardness from language choice alone.
* **RST as the map** — Markdown/TXT remain the detailed bodies; ``README.rst``
  files are the cross-linked table of contents for GitHub.

License and standards note
--------------------------

Educational and research use. NASA / JPL practices referenced here are treated
as publicly described engineering guidance. This pack does **not** by itself
constitute DO-178C, MISRA, or tool-qualification approval. For Rust limits and
next work items, see `rust/review_gaps.md <rust/review_gaps.md>`_.
