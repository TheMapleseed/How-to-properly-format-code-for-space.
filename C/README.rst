NASA C Rules and Standards (``C/``)
==================================

This directory (``C/``) is the **NASA C** compliance corpus for this
repository.
Peer standards (same safety intent, separate trees):

* Rust: `../rust/README.rst <../rust/README.rst>`_
* Assembly: `../asm/README.rst <../asm/README.rst>`_

Repository index: `../README.rst <../README.rst>`_.

Core standards
--------------

* `power_of_10.md <power_of_10.md>`_ — The Power of 10 rules for safety-critical code
* `style_guide.md <style_guide.md>`_ — Flight Dynamics Division C style guide
* `compliance_checklist.md <compliance_checklist.md>`_ — C audit checklist
* `misra_c_guidelines.md <misra_c_guidelines.md>`_ — MISRA C guidelines (NASA alignment)
* `jpl_coding_standards.md <jpl_coding_standards.md>`_ — JPL coding standards

Architecture, memory, and environment
-------------------------------------

* `architecture_memory_guidelines.md <architecture_memory_guidelines.md>`_ —
  Processor architectures and NASA-approved memory practices
* `aerospace_environmental_guidelines.md <aerospace_environmental_guidelines.md>`_ —
  Radiation, thermal, vibration, EMI/EMC considerations
* `compiler_specific_guidelines.md <compiler_specific_guidelines.md>`_ —
  GCC/Clang/MSVC flags, portability, hardening

Errors, resources, timing, and commands
---------------------------------------

* `error_handling_guidelines.md <error_handling_guidelines.md>`_ —
  Return codes, logging, degradation, fault handling
* `resource_management_guidelines.md <resource_management_guidelines.md>`_ —
  Margins, oversubscription, usage measurement
* `real_time_timing_guidelines.md <real_time_timing_guidelines.md>`_ —
  Determinism, WCET, scheduling
* `command_control_guidelines.md <command_control_guidelines.md>`_ —
  Command ACK, validation, fault response

Concurrency, readability, and testing
-------------------------------------

* `concurrency_thread_safety.md <concurrency_thread_safety.md>`_ —
  Threads, locks, deadlock prevention
* `enhanced_code_readability.md <enhanced_code_readability.md>`_ —
  Naming, formatting, modular design
* `testing_verification_guidelines.md <testing_verification_guidelines.md>`_ —
  Unit, integration, performance, safety testing
* `enhanced_testing_verification.md <enhanced_testing_verification.md>`_ —
  Off-nominal testing, reliability, fault injection

Industry integration
--------------------

* `industry_standards_integration.md <industry_standards_integration.md>`_ —
  DO-178C, DO-254, ARP4754A, ECSS, ISO 26262, IEC 61508, FAA-oriented notes

Crosswalk to Rust and Assembly
------------------------------

* Rust: `../rust/README.rst <../rust/README.rst>`_ ·
  `../rust/c_to_rust_mapping.md <../rust/c_to_rust_mapping.md>`_
* Assembly (boot/ISR/leaves): `../asm/README.rst <../asm/README.rst>`_ ·
  `../asm/c_to_asm_mapping.md <../asm/c_to_asm_mapping.md>`_

Mechanical checking for C
-------------------------

Authoritative engine: **Cobra** (NASA/JPL-origin) with ``p10`` / ``jpl`` rule
libraries, vendored at `../third_party/cobra <../third_party/README.rst>`_.

.. code-block:: bash

   tools/setup_cobra.sh
   tools/nasa_check.py path/to/file.c
   tools/cobra_check.py --ruleset p10 path/to/file.c

Local heuristics (``tools/compliance_checker.py``) support ML labeling and are
**secondary** to Cobra. Unified multi-language CLI also covers Rust/Asm peers:
`../tools/README.rst <../tools/README.rst>`_.

Current pack state: `../docs/current_system_state.md <../docs/current_system_state.md>`_.

Related repository sections
---------------------------

* `NASA-aligned Rust <../rust/README.rst>`_
* `NASA-aligned Assembly <../asm/README.rst>`_
* `Documentation (docs/) <../docs/README.rst>`_
* `Training data <../training_data/README.rst>`_
* `Tools <../tools/README.rst>`_
* `Third-party Cobra <../third_party/README.rst>`_
* `ML models <../ml_models/README.rst>`_
