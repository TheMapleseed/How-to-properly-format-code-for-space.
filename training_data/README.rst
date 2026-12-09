Training Data
=============

Labeled **C** examples for training and evaluating NASA coding-standard
compliance models. Repository index: `../README.rst <../README.rst>`_.

Current state
-------------

* Dataset is **C-only** today (Power of 10 / style labels aligned with ``C/``).
* Mechanical gates for Rust and Assembly use peer checkers under
  ``tools/nasa_check.py``; they are **not** yet represented as labeled JSON here.
* Prefer Cobra / ``nasa_check`` for assurance; use these labels for ML experiments.
* Detail: `../docs/current_system_state.md <../docs/current_system_state.md>`_.

Dataset metadata
----------------

* `dataset_metadata.json <dataset_metadata.json>`_ — Dataset structure and annotations

Compliant examples
------------------

* `example_001.json <compliant_examples/example_001.json>`_ — Basic NASA compliance
* `example_002.json <compliant_examples/example_002.json>`_ — Intermediate patterns
* `example_003.json <compliant_examples/example_003.json>`_ — Aerospace engine control
* `example_004.json <compliant_examples/example_004.json>`_ — Flight control systems
* `example_005.json <compliant_examples/example_005.json>`_ — ARM Cortex-M specific
* `example_006.json <compliant_examples/example_006.json>`_ — PowerPC e500 specific
* `example_007.json <compliant_examples/example_007.json>`_ — x86-64 specific

Non-compliant examples
----------------------

* `example_001.json <non_compliant_examples/example_001.json>`_
* `example_002.json <non_compliant_examples/example_002.json>`_
* `example_003.json <non_compliant_examples/example_003.json>`_
* `example_004.json <non_compliant_examples/example_004.json>`_

Notes
-----

* Labels align with rules under `../C/README.rst <../C/README.rst>`_.
* Checker fixtures (not ML labels) for all three languages live under
  `../tools/fixtures/ <../tools/README.rst>`_.
* Rust-labeled samples are not yet present; see
  `../rust/review_gaps.md <../rust/review_gaps.md>`_.
* Asm-labeled samples are not yet present.

Related sections
----------------

* `ML models <../ml_models/README.rst>`_
* `Tools (nasa_check / data generation) <../tools/README.rst>`_
* `NASA C rules <../C/README.rst>`_
