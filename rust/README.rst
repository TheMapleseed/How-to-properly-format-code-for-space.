NASA-Aligned Rust Standard
==========================

This directory is the **Rust** standard for this repository. It is a **peer** of
`c-rules/ <../c-rules/README.rst>`_ (NASA **C**) and
`asm/ <../asm/README.rst>`_ (NASA-aligned **Assembly**)—same assurance mission,
separate trees, flat top-level layout.

It defines how Rust must be **architected, formatted, named, documented, and
written** so flight software matches the safety intent and reviewability NASA
requires of C (Power of 10, Flight Dynamics style, JPL practices, and related
guides under ``c-rules/``).

* Parent index: `repository README <../README.rst>`_
* C rules index: `c-rules/README.rst <../c-rules/README.rst>`_
* Assembly index: `asm/README.rst <../asm/README.rst>`_
* Docs index: `docs/README.rst <../docs/README.rst>`_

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

* `architecture.md <architecture.md>`_ —
  Crate layout, Power of 10 mapping, memory, concurrency, real-time, FFI, FDIR.
  C counterparts: `power_of_10.md <../c-rules/power_of_10.md>`_,
  `architecture_memory_guidelines.md <../c-rules/architecture_memory_guidelines.md>`_,
  and related concurrency / timing / resource / command guides under ``c-rules/``.

* `style_formatting.md <style_formatting.md>`_ —
  How Rust must be **formatted and written** (naming, rustfmt, docs, control
  style, types, casts). C counterparts:
  `style_guide.md <../c-rules/style_guide.md>`_,
  MISRA / JPL intent under ``c-rules/``.

* `readability.md <readability.md>`_ —
  Modular design, comments, maintainability.
  C counterpart:
  `enhanced_code_readability.md <../c-rules/enhanced_code_readability.md>`_.

* `toolchain.md <toolchain.md>`_ —
  rustc/Cargo pinning, profiles, lints, targets, tool qualification honesty.
  C counterpart:
  `compiler_specific_guidelines.md <../c-rules/compiler_specific_guidelines.md>`_.

* `testing.md <testing.md>`_ —
  Unit/integration/off-nominal/WCET testing with flight vs verify separation.
  C counterparts: testing and enhanced testing guides under ``c-rules/``.

* `c_to_rust_mapping.md <c_to_rust_mapping.md>`_ —
  Side-by-side NASA C rule/style → required Rust form.

* `compliance_checklist.md <compliance_checklist.md>`_ —
  Audit checklist for NASA-aligned Rust.
  C counterpart:
  `compliance_checklist.md <../c-rules/compliance_checklist.md>`_.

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

Non-goals
---------

* Claiming MISRA-C or DO-178C compliance solely by using Rust
* Allowing idiomatic happy-path Rust (``unwrap``, heap, unbounded iterators) in
  flight code
* Replacing environmental hardening (radiation, watchdog, FDIR) with language
  features

Relationship to ``c-rules/``
--------------------------

``c-rules/`` remains the NASA **C** compliance corpus and primary ML training
source for C. ``rust/`` is the **Rust** corpus at the same repository level:
same safety mission, no nesting under C rules.

Related repository sections
---------------------------

* `NASA C rules <../c-rules/README.rst>`_
* `NASA-aligned Assembly <../asm/README.rst>`_
* `Documentation <../docs/README.rst>`_
* `Training data <../training_data/README.rst>`_
* `Tools <../tools/README.rst>`_
* `ML models <../ml_models/README.rst>`_
