NASA-Aligned Rust Standard
==========================

This directory is the **Rust** standard for this repository. It is a **peer** of
`C/ <../C/README.rst>`_ (NASA **C**) and
`asm/ <../asm/README.rst>`_ (NASA-aligned **Assembly**)—same assurance mission,
separate trees, flat top-level layout.

It defines how Rust must be **architected, formatted, named, documented, and
written** so flight software matches the safety intent and reviewability NASA
requires of C (Power of 10, Flight Dynamics style, JPL practices, and related
guides under ``C/``).

* Parent index: `repository README <../README.rst>`_
* C rules index: `C/README.rst <../C/README.rst>`_
* Assembly index: `asm/README.rst <../asm/README.rst>`_
* Docs index: `docs/README.rst <../docs/README.rst>`_
* Mechanical check: `tools/nasa_check.py <../tools/nasa_check.py>`_ (Rust peer
  P10 engine; Cobra covers C only)

Why a separate peer tree
------------------------

Rust is not automatically NASA-safe. The borrow checker removes many memory and
data-race defects; it does **not** replace:

* Bounded control flow and WCET discipline
* Static resource and allocation policy
* Explicit fault handling (no panics on flight paths)
* Descriptive, reviewable formatting and naming
* Modular structure suitable for independent review

**Edition:** Rust **2024** for all crates under this standard.

Document map
------------

* `power_of_10.md <power_of_10.md>`_ —
  **Power of 10 for Rust** — same Holzmann/JPL shapes as
  `../C/power_of_10.md <../C/power_of_10.md>`_, forced by
  ``tools/nasa_check.py`` + `clippy.toml <clippy.toml>`_ /
  `flight_lints.toml <flight_lints.toml>`_.

* `architecture.md <architecture.md>`_ —
  Crate layout, deeper Power of 10 mapping, memory, concurrency, real-time, FFI, FDIR.
  C counterparts: `power_of_10.md <../C/power_of_10.md>`_,
  `architecture_memory_guidelines.md <../C/architecture_memory_guidelines.md>`_,
  and related concurrency / timing / resource / command guides under ``C/``.

* `style_formatting.md <style_formatting.md>`_ —
  How Rust must be **formatted and written** (naming, rustfmt, docs, control
  style, types, casts). C counterparts:
  `style_guide.md <../C/style_guide.md>`_,
  MISRA / JPL intent under ``C/``.

* `readability.md <readability.md>`_ —
  Modular design, comments, maintainability.
  C counterpart:
  `enhanced_code_readability.md <../C/enhanced_code_readability.md>`_.

* `toolchain.md <toolchain.md>`_ —
  rustc/Cargo pinning, profiles, lints, targets, tool qualification honesty.
  C counterpart:
  `compiler_specific_guidelines.md <../C/compiler_specific_guidelines.md>`_.
* `clippy.toml <clippy.toml>`_ · `flight_lints.toml <flight_lints.toml>`_ —
  Lint tables that **deny** unwrap/panic/indexing/undocumented unsafe/too many
  arguments — forcing NASA shapes in CI.

* `testing.md <testing.md>`_ —
  Unit/integration/off-nominal/WCET testing with flight vs verify separation.
  C counterparts: testing and enhanced testing guides under ``C/``.

* `c_to_rust_mapping.md <c_to_rust_mapping.md>`_ —
  Side-by-side NASA C rule/style → required Rust form.

* `compliance_checklist.md <compliance_checklist.md>`_ —
  Audit checklist for NASA-aligned Rust.
  C counterpart:
  `compliance_checklist.md <../C/compliance_checklist.md>`_.

* `review_gaps.md <review_gaps.md>`_ —
  Accuracy corrections and known incompleteness vs the C corpus (read this
  before claiming full parity).

How to use
----------

1. **Architecture first** — crate boundaries and ``no_std`` / no-alloc /
   ``unsafe`` policy per `architecture.md <architecture.md>`_.
2. **Write to the style standard** — every flight module follows
   `style_formatting.md <style_formatting.md>`_ and
   `readability.md <readability.md>`_.
3. **Map from C when porting or comparing** —
   `c_to_rust_mapping.md <c_to_rust_mapping.md>`_.
4. **Gate releases** with
   `compliance_checklist.md <compliance_checklist.md>`_ and CI
   (rustfmt, Clippy, cargo deny).
5. **Force P10 compliance mechanically** —

   .. code-block:: bash

      tools/nasa_check.py path/to/flight.rs
      # In flight workspace Cargo.toml: include lints from flight_lints.toml
      cargo clippy --all-targets -- -D warnings

   Peer engine (not Cobra): `../tools/checkers/rust_p10.py` implements
   `power_of_10.md <power_of_10.md>`_ rule-by-rule. Clippy/lints close the
   same shapes at compile time.

Non-goals
---------

* Claiming MISRA-C or DO-178C compliance solely by using Rust
* Allowing idiomatic happy-path Rust (``unwrap``, heap, unbounded iterators) in
  flight code
* Replacing environmental hardening (radiation, watchdog, FDIR) with language
  features
* Claiming Cobra natively analyzes Rust (it does not; peer checker is used)

Relationship to ``C/``
--------------------------

``C/`` remains the NASA **C** compliance corpus and primary ML training
source for C. ``rust/`` is the **Rust** corpus at the same repository level:
same safety mission, no nesting under C rules. C uses Cobra; Rust uses the
peer engine under ``tools/nasa_check.py``.

Related repository sections
---------------------------

* `NASA C rules <../C/README.rst>`_
* `NASA-aligned Assembly <../asm/README.rst>`_
* `Documentation <../docs/README.rst>`_ ·
  `Current system state <../docs/current_system_state.md>`_
* `Training data <../training_data/README.rst>`_
* `Tools <../tools/README.rst>`_
* `Third-party Cobra (C only) <../third_party/README.rst>`_
* `ML models <../ml_models/README.rst>`_
