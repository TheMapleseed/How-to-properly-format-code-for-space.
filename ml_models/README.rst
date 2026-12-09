ML Models
=========

Training and evaluation scripts for **NASA C** compliance models.
Repository index: `../README.rst <../README.rst>`_.

Current policy
--------------

* The **deterministic checker** (``tools.compliance_checker.NASAComplianceChecker``,
  and for flight gates **Cobra** via ``tools/nasa_check.py``) is the source of
  truth for Power of 10 / style findings.
* ML scores are **advisory**. Do not override critical mechanical findings with
  a model score in an assurance argument.
* Neural checkpoints are saved/loaded as ``state_dict``; load prefers
  ``torch.load(..., weights_only=True)``.
* Joblib/pickle models load only when explicitly allowed for **trusted local**
  artifacts (pickle can execute code).

Multi-language note: labeled training data and these scripts target **C**.
Rust/Asm mechanical checks use peer engines under ``tools/nasa_check.py``; they
are not yet covered by ``training_data/`` JSON.

Configuration and dependencies
------------------------------

* `requirements.txt <requirements.txt>`_ — Python package requirements
* `training_config.json <training_config.json>`_ — Training configuration

Scripts
-------

* `compliance_model.py <compliance_model.py>`_ — Shared ``ComplianceClassifier``
* `train_compliance_model.py <train_compliance_model.py>`_ — Model training entry point
* `evaluate_compliance.py <evaluate_compliance.py>`_ — Evaluation entry point
  (checker-first, optional ML)

Typical usage
-------------

.. code-block:: bash

   # Prefer mechanical gates for C/Rust/Asm:
   tools/nasa_check.py path/to/file.c

   # Optional ML evaluation (C):
   cd ml_models
   python3 evaluate_compliance.py --code-file ../tools/fixtures/bad_flight.c
   python3 train_compliance_model.py --data-dir ../training_data --model-type traditional

Related sections
----------------

* `Current system state <../docs/current_system_state.md>`_
* `Training data <../training_data/README.rst>`_
* `Tools <../tools/README.rst>`_
* `NASA C rules <../C/README.rst>`_
* `Documentation <../docs/README.rst>`_
