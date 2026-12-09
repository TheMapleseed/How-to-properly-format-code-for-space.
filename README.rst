NASA C Code Compliance ML Training Guide
========================================

This repository provides a machine learning training dataset and rule corpus for
assessing **C** code against NASA safety-critical coding standards. It also
provides a **peer** NASA-aligned **Rust** standard with the same assurance
goals.

Repository layout (peers, not nested)
-------------------------------------

::

    nasaC/
    ├── README.rst                 # This file
    ├── rules/                     # NASA C rules and standards
    ├── rust/                      # NASA-aligned Rust standard (peer to rules/)
    │   └── README.rst
    ├── training_data/             # ML training dataset (C examples)
    ├── ml_models/                 # Training and evaluation scripts
    ├── tools/                     # Compliance checkers and utilities
    └── docs/                      # Deployment and API documentation

Standards entry points
----------------------

* `NASA C rules index (Power of 10) <rules/power_of_10.md>`_
* `NASA C style guide <rules/style_guide.md>`_
* `NASA C compliance checklist <rules/compliance_checklist.md>`_
* `NASA-aligned Rust standard <rust/README.rst>`_

Rust documents (also listed in ``rust/README.rst``):

* `Architecture <rust/architecture.md>`_
* `Style and formatting <rust/style_formatting.md>`_
* `Readability <rust/readability.md>`_
* `Toolchain / compiler <rust/toolchain.md>`_
* `Testing and verification <rust/testing.md>`_
* `C to Rust mapping <rust/c_to_rust_mapping.md>`_
* `Rust compliance checklist <rust/compliance_checklist.md>`_
* `Review gaps / incompleteness <rust/review_gaps.md>`_

Purpose
-------

This guide serves as training material for models and reviewers to learn:

* NASA C coding standards and common violations
* Safety-critical programming requirements
* How Rust must be architected, formatted, and written to match NASA C safety
  and reviewability intent (see `rust/README.rst <rust/README.rst>`_)

NASA C rule documents (``rules/``)
----------------------------------

* `power_of_10.md <rules/power_of_10.md>`_ — The Power of 10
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

Getting started
---------------

1. Review C coding rules in `rules/ <rules/power_of_10.md>`_.
2. Review the Rust standard in `rust/README.rst <rust/README.rst>`_ when
   targeting Rust flight software.
3. Examine examples in ``training_data/``.
4. Use scripts in ``ml_models/`` and ``tools/``.
5. See `docs/deployment_guide.md <docs/deployment_guide.md>`_ for deployment.

Key capabilities
----------------

* Structured C training data with rule-based annotations
* Coverage of NASA, MISRA C, and JPL practices
* Error handling, real-time, concurrency, resources, and command control
* Architecture coverage for ARM, PowerPC, x86, and RISC-V
* Peer Rust standard: architecture, style/formatting, readability, mapping,
  checklist (edition 2024, ``no_std`` / no-alloc flight discipline)

Documentation
-------------

* `API reference <docs/api_reference.md>`_
* `Deployment guide <docs/deployment_guide.md>`_
* `Performance benchmarks <docs/performance_benchmarks.md>`_

License and standards note
--------------------------

This project is for educational and research purposes. NASA coding standards
referenced here are used as publicly described engineering guidance. The Rust
material defines a **NASA-aligned** practice set; it does not by itself certify
DO-178C or MISRA compliance.
