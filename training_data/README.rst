Training Data
=============

Labeled C examples for training and evaluating NASA coding-standard compliance
models. Repository index: `../README.rst <../README.rst>`_.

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

* Labels align with rules under `../c-rules/README.rst <../c-rules/README.rst>`_.
* Rust-labeled samples are not yet present; see
  `../rust/review_gaps.md <../rust/review_gaps.md>`_.

Related sections
----------------

* `ML models <../ml_models/README.rst>`_
* `Tools (data generation) <../tools/README.rst>`_
* `NASA C rules <../c-rules/README.rst>`_
