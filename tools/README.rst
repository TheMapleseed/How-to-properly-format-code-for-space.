Tools
=====

Mechanical compliance tooling for the triple peer corpus (``C/``, ``rust/``,
``asm/``). Repository index: `../README.rst <../README.rst>`_.

Detailed narrative: `../docs/current_system_state.md <../docs/current_system_state.md>`_.

Unified multi-language checker
------------------------------

* `nasa_check.py <nasa_check.py>`_ — **Primary entry point** for C, Rust, and Assembly

================== ============================================================
Language           Engine
================== ============================================================
C / headers        **Cobra** ``-f p10`` / ``jpl`` (NASA/JPL-origin)
Rust (``.rs``)     Peer P10 intent — `checkers/rust_p10.py <checkers/rust_p10.py>`_
Asm (``.S``/``.s``) Peer P10 intent — `checkers/asm_p10.py <checkers/asm_p10.py>`_
================== ============================================================

Cobra does **not** ship Rust or Asm Power of 10 libraries. Peer engines encode
the same safety intent as ``rust/`` and ``asm/``.

.. code-block:: bash

   git submodule update --init --recursive third_party/cobra
   tools/setup_cobra.sh
   tools/nasa_check.py path/to/file.c path/to/file.rs path/to/file.S
   tools/nasa_check.py -r src/
   tools/nasa_check.py --json --also-jpl flight.c

Shared report types: `checkers/common.py <checkers/common.py>`_
(``Finding``, ``CheckReport``). Cobra bridge:
`checkers/c_cobra.py <checkers/c_cobra.py>`_.

Authoritative C checker (Cobra)
-------------------------------

**Cobra** is the open NASA/JPL-origin analyzer we vendor — not a NASA.gov
download named “compliance checker,” and not our Python heuristics.

* Vendor notes: `../third_party/README.rst <../third_party/README.rst>`_
* `setup_cobra.sh <setup_cobra.sh>`_ — init submodule + build ``cobra`` /
  ``scope_check`` → ``third_party/cobra_bin/``
* `cobra_check.py <cobra_check.py>`_ — run ``-f p10`` or ``-f jpl`` directly

Local C heuristics (secondary)
------------------------------

* `compliance_checker.py <compliance_checker.py>`_ — Deterministic local
  heuristics (comment/string-aware). Preferred for ML labeling; **secondary**
  to Cobra for assurance. Wired into ``nasa_check --also-heuristics`` and into
  ``ml_models/evaluate_compliance.py``.

Static analysis and tests
-------------------------

* `static_analysis_integration.py <static_analysis_integration.py>`_ —
  Cobra + cppcheck (XML) + clang-tidy + splint + flawfinder (CSV) when present
* `test_compliance_system.py <test_compliance_system.py>`_ — Heuristic tests,
  parser units, unified C/Rust/Asm fixture routing
* `fixtures/` — Good/bad samples for C, Rust, Asm

Other scripts
-------------

* `generate_training_data.py <generate_training_data.py>`_ — Training data helper
* `requirements.txt <requirements.txt>`_ — Python deps for tools

Reliability notes
-----------------

* Checker findings are structured (severity, rule id, line, engine).
* Missing third-party analyzers return empty results — they do not invent hits.
* Torch/joblib loading in ML evaluate is hardened (trusted-model policy).
* Do not claim DO-178C or “official NASA certification” from these tools alone.

Related sections
----------------

* `Third-party Cobra <../third_party/README.rst>`_
* `Training data <../training_data/README.rst>`_
* `ML models <../ml_models/README.rst>`_
* `NASA C rules <../C/README.rst>`_
* `Rust standard <../rust/README.rst>`_
* `Assembly standard <../asm/README.rst>`_
* `Documentation <../docs/README.rst>`_
