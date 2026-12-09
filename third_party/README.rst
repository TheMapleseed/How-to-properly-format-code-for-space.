Third-party tools
=================

Cobra (NASA/JPL-origin compliance checker)
------------------------------------------

There is **no** single binary published by NASA named “NASA Compliance Checker.”
The open tool that matches that role for Power of 10 / JPL C rules is **Cobra**:

* Upstream: https://github.com/nimble-code/Cobra
* Origin: version 1 developed at NASA/JPL (Gerard Holzmann), cleared for public
  release in 2016; later versions by Nimble Research under the same license
* Rule libraries used here: ``p10``, ``jpl`` (also ships MISRA, CWE, …)

This repository vendors Cobra as a **git submodule** at ``third_party/cobra``.

Setup
~~~~~

.. code-block:: bash

   git submodule update --init --recursive third_party/cobra
   tools/setup_cobra.sh
   tools/cobra_check.py --ruleset p10 path/to/file.c
   tools/cobra_check.py --ruleset jpl path/to/file.c

Built binaries are copied to ``third_party/cobra_bin/`` (not committed).

Multi-language coverage
~~~~~~~~~~~~~~~~~~~~~~~

============================= ================================================
Language                      Engine
============================= ================================================
C / headers                   **Cobra** ``-f p10`` / ``-f jpl`` (this submodule)
Rust (``.rs``)                Peer checker ``tools/checkers/rust_p10.py``
Assembly (``.S`` / ``.s``)    Peer checker ``tools/checkers/asm_p10.py``
============================= ================================================

Unified entry point: ``tools/nasa_check.py``.

Cobra does **not** provide Rust or Asm Power of 10 libraries. Peer engines
encode the same safety intent documented under ``rust/`` and ``asm/``.

How this relates to other tools
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

============================= ================================================
Component                     Role
============================= ================================================
Cobra ``-f p10`` / ``-f jpl`` Authoritative mechanical P10/JPL checks for **C**
``tools/nasa_check.py``       Routes C → Cobra; Rust/Asm → peer P10 engines
``tools/compliance_checker.py`` Local C heuristics for ML/training convenience
Commercial CodeSonar (P10)    Used historically at JPL; **not** redistributable
============================= ================================================

Do **not** claim DO-178C credit or “official NASA certification” from running
these tools alone.

Further reading
~~~~~~~~~~~~~~~

* Pack state: `../docs/current_system_state.md <../docs/current_system_state.md>`_
* Deploy: `../docs/deployment_guide.md <../docs/deployment_guide.md>`_
* API: `../docs/api_reference.md <../docs/api_reference.md>`_
* Tools index: `../tools/README.rst <../tools/README.rst>`_
