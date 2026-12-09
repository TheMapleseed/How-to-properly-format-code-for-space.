NASA-Aligned Assembly Standard
==============================

This directory is the **Assembly** standard for this repository. It is a
**peer** of `C/ <../C/README.rst>`_ (NASA **C**) and
`rust/ <../rust/README.rst>`_ (NASA-aligned **Rust**)—same assurance mission,
separate tree, flat top-level layout.

It defines how assembly must be **structured, written, commented, and
integrated with C** so low-level flight code preserves the safety intent of
NASA C (Power of 10 analyzability, bounded time/memory, explicit faults,
reviewable style).

* Parent index: `repository README <../README.rst>`_
* C rules index: `C/README.rst <../C/README.rst>`_
* Rust index: `rust/README.rst <../rust/README.rst>`_
* Mechanical check: `tools/nasa_check.py <../tools/nasa_check.py>`_ (Asm peer
  P10 engine; Cobra covers C only)

Why assembly needs its own peer tree
------------------------------------

Flight software still uses assembly for:

* Boot / reset / vector tables
* Context switch and interrupt prologue/epilogue
* Privileged register and barrier sequences
* Cycle-critical leaf routines (with WCET evidence)
* ABI shims to C (and occasionally Rust)

Assembly has **no** borrow checker and weak type system. NASA C discipline must
be applied *more* strictly: every branch, loop bound, stack use, and register
clobber is a review artifact.

Document map
------------

* `power_of_10.md <power_of_10.md>`_ —
  **Power of 10 for Assembly** — same Holzmann/JPL shapes as
  `../C/power_of_10.md <../C/power_of_10.md>`_, forced by
  ``tools/nasa_check.py`` + `assembler_gates.md <assembler_gates.md>`_.
* `architecture.md <architecture.md>`_ —
  Role of asm in the flight stack, deeper Power of 10 mapping, stack/ISR/ABI
  rules, memory map, forbidden patterns.
* `style_formatting.md <style_formatting.md>`_ —
  How asm must be **formatted and written** (labels, comments, naming,
  listing layout) for NASA-grade review.
* `c_to_asm_mapping.md <c_to_asm_mapping.md>`_ —
  Side-by-side NASA C rule/style → required assembly form.
* `toolchain.md <toolchain.md>`_ —
  Assemblers, listing outputs, link scripts, mixed C/asm builds.
* `assembler_gates.md <assembler_gates.md>`_ —
  CI/listing/warning gates that force NASA asm shapes.
* `compliance_checklist.md <compliance_checklist.md>`_ —
  Audit checklist for NASA-aligned assembly.

How to use
----------

1. Prefer **C (or NASA-aligned Rust)** for application logic; keep asm to the
   minimum surface justified in the safety case
   (`architecture.md <architecture.md>`_).
2. Write every routine to
   `style_formatting.md <style_formatting.md>`_ and the Power of 10 mapping.
3. Cross-check with `c_to_asm_mapping.md <c_to_asm_mapping.md>`_ when porting
   from C patterns or reviewing mixed modules.
4. Gate releases with
   `compliance_checklist.md <compliance_checklist.md>`_ and
   `toolchain.md <toolchain.md>`_ (listings, maps, warnings-as-errors).
5. **Force P10 compliance mechanically** —

   .. code-block:: bash

      tools/nasa_check.py path/to/leaf.S
      # warnings-as-errors + listings — see assembler_gates.md

   Peer engine (not Cobra): `../tools/checkers/asm_p10.py` implements
   `power_of_10.md <power_of_10.md>`_ rule-by-rule. Confirm on listings.

Non-goals
---------

* Replacing the C corpus with asm-first application code
* Claiming that hand-tuned asm is automatically WCET-safe without measurement
* One universal syntax — principles are ISA-agnostic; examples note ARM /
  RISC-V / PowerPC / x86 differences where needed
* Self-modifying code, unbounded spin loops, or undocumented privileged ops
* Claiming Cobra natively analyzes assembly P10 (it does not; peer checker is used)

Related repository sections
---------------------------

* `NASA C rules <../C/README.rst>`_
* `NASA-aligned Rust <../rust/README.rst>`_
* `Documentation <../docs/README.rst>`_ ·
  `Current system state <../docs/current_system_state.md>`_
* `Training data <../training_data/README.rst>`_
* `Tools <../tools/README.rst>`_
* `Third-party Cobra (C only) <../third_party/README.rst>`_
