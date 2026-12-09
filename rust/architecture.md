# NASA-Aligned Rust Architecture for Safety-Critical Systems

## Overview

This document is part of the standalone **NASA-aligned Rust standard** in [`rust/`](README.rst) (peer to [`c-rules/`](../c-rules/power_of_10.md), not nested under it). It describes how **Rust flight software must be architected** to preserve the same safety intent as the NASA C corpus.

For **how Rust must be formatted and written** (naming, rustfmt, rustdoc, control style), see [`style_formatting.md`](style_formatting.md), [`readability.md`](readability.md), and the C→Rust crosswalk [`c_to_rust_mapping.md`](c_to_rust_mapping.md). Audit with [`compliance_checklist.md`](compliance_checklist.md). Index: [`README.rst`](README.rst).

It covers architecture equivalent to:

- The Power of 10 (Holzmann / JPL)
- NASA Flight Dynamics Division style and safety practices (structure; writing detail is in the style docs)
- JPL coding standards
- MISRA-oriented analyzability goals (translated, not literal)
- Error handling, real-time timing, concurrency, resource margins, command control, testing/verification, architecture/memory, and aerospace environmental guidelines already documented for C

Rust’s type system and borrow checker eliminate many defect classes that C must police with process and review. That is **necessary but not sufficient**. NASA-grade assurance still requires:

1. Deterministic control flow and bounded execution
2. No heap allocation on flight paths (unless a formally approved static allocator is in the safety case)
3. Explicit, total error handling (no panics in flight)
4. A minimized, inventoried `unsafe` surface
5. Static resources with measurable margins
6. Tooling gates that make non-compliance fail CI
7. NASA-grade formatting, naming, and documentation (see style/readability docs)

**Compliance definition**: equivalent or stronger guarantees than NASA C—not a literal transliteration of C idioms. Prefer making violations unrepresentable; where the language allows unsafe patterns, architecture and lints must forbid them.

**Edition**: All crates use Rust **edition 2024**.

**Related C documents**: [`../c-rules/power_of_10.md`](../c-rules/power_of_10.md), [`../c-rules/architecture_memory_guidelines.md`](../c-rules/architecture_memory_guidelines.md), [`../c-rules/error_handling_guidelines.md`](../c-rules/error_handling_guidelines.md), [`../c-rules/concurrency_thread_safety.md`](../c-rules/concurrency_thread_safety.md), [`../c-rules/real_time_timing_guidelines.md`](../c-rules/real_time_timing_guidelines.md), [`../c-rules/resource_management_guidelines.md`](../c-rules/resource_management_guidelines.md), [`../c-rules/command_control_guidelines.md`](../c-rules/command_control_guidelines.md), [`../c-rules/testing_verification_guidelines.md`](../c-rules/testing_verification_guidelines.md), [`../c-rules/aerospace_environmental_guidelines.md`](../c-rules/aerospace_environmental_guidelines.md), [`../c-rules/jpl_coding_standards.md`](../c-rules/jpl_coding_standards.md), [`../c-rules/misra_c_guidelines.md`](../c-rules/misra_c_guidelines.md), [`../c-rules/style_guide.md`](../c-rules/style_guide.md), [`../c-rules/enhanced_code_readability.md`](../c-rules/enhanced_code_readability.md).

---

## 1. Design Principles (Safety Intent Matrix)

| NASA C intent | Rust architectural response | Primary enforcement |
|---|---|---|
| Predictable control flow | No recursion; `panic = "abort"`; structured `Result` | Call-graph review, Clippy, linker profile |
| Bounded loops / WCET | Const caps; fixed arrays; no unbounded iterators | Code review, WCET harness |
| No dynamic allocation | `#![no_std]` + no `alloc`; static pools | `cargo deny`, feature gates |
| Simple interfaces | ≤2 params; param structs; shallow generics | API review checklist |
| Limited indirection | Values/`&`/`&mut`; raw ptrs only in FFI/HAL | `forbid(unsafe_code)` on core |
| Analyzable exits | Audited early-return or single terminal `Result` | Style gate |
| No preprocessor sprawl | `const` / `const fn`; cfg only at BSP | Feature policy |
| No hidden expression side effects | Separate bind vs condition | Style + Clippy |
| Warnings as defects | `deny(warnings)`, Clippy in CI | CI |
| Resource margins | Static capacity + usage telemetry | Runtime monitors |
| Thread safety | Static tasks; SPSC rings; ordered locks | Concurrency review |
| Command integrity | Validate → ACK → execute → complete | State machine types |
| Environmental hardening | Scrub hooks, checksummed state, TMR seams | Mission architecture |

---

## 2. Workspace and Crate Architecture

### 2.1 Required layered shape

```
flight_workspace/
├── Cargo.toml                      # workspace: edition 2024, shared lints
├── flight_app/                     # binary: init, schedule, top-level FDIR
├── nasa_types/                     # errors, IDs, units, newtypes (no_std, no unsafe)
├── nasa_core/                      # mission/flight logic (no_std, no_alloc, forbid unsafe)
├── nasa_runtime/                   # static pools, clocks, watchdogs, rings
├── nasa_hal/                       # MCU/peripheral drivers (audited unsafe)
├── nasa_ffi/                       # C/OS ABI only
├── nasa_bsp_<board>/               # board bring-up; cfg lives here
├── nasa_telemetry/                 # packing/CRC; no_std
├── nasa_command/                   # command validation & ACK state machines
└── nasa_verify/                    # host tests, fault injection, HIL helpers (std OK)
```

### 2.2 Dependency rules (hard)

1. **`nasa_core` depends only on `nasa_types`** (and approved pure math crates with no alloc).
2. **`nasa_core`**: `#![no_std]`, no `alloc`, `#![forbid(unsafe_code)]`, no I/O, no time bases except injected traits implemented outside core for verify only.
3. **All `unsafe` lives in** `nasa_hal`, `nasa_runtime` (minimal), or `nasa_ffi`.
4. **Flight binary depends inward**; `nasa_verify` is never a flight dependency.
5. **No cyclic crate deps.**
6. **Default features empty** on flight crates; optional features named in the safety case.
7. **`unsafe` block count + LOC** are release metrics (trend must not grow without waiver).

### 2.3 Workspace Cargo skeleton

```toml
[workspace]
resolver = "3"
members = [
    "flight_app",
    "nasa_types",
    "nasa_core",
    "nasa_runtime",
    "nasa_hal",
    "nasa_ffi",
    "nasa_telemetry",
    "nasa_command",
    "nasa_verify",
]
default-members = ["flight_app"]

[workspace.package]
edition = "2024"
license = "LicenseRef-Proprietary"
rust-version = "1.85"

[workspace.lints.rust]
unsafe_op_in_unsafe_fn = "deny"
missing_docs = "warn"

[workspace.lints.clippy]
unwrap_used = "deny"
expect_used = "deny"
panic = "deny"
todo = "deny"
unimplemented = "deny"
undocumented_unsafe_blocks = "deny"
indexing_slicing = "deny"
arithmetic_side_effects = "warn"
float_cmp = "deny"

[profile.flight]
inherits = "release"
panic = "abort"
lto = true
codegen-units = 1
opt-level = "z"
overflow-checks = true
debug = false
strip = "symbols"
```

### 2.4 Per-crate attributes

**Trust core (`nasa_core`, `nasa_types`, `nasa_command` logic):**

```rust
#![no_std]
#![forbid(unsafe_code)]
#![deny(warnings)]
#![deny(clippy::unwrap_used)]
#![deny(clippy::expect_used)]
#![deny(clippy::panic)]
#![deny(clippy::indexing_slicing)]
```

**HAL / FFI (unsafe allowed, inventory required):**

```rust
#![no_std]
#![deny(warnings)]
#![deny(unsafe_op_in_unsafe_fn)]
#![deny(clippy::undocumented_unsafe_blocks)]
#![deny(clippy::unwrap_used)]
#![deny(clippy::expect_used)]
#![deny(clippy::panic)]
```

Host/`nasa_verify` may use `std` and relax panic lints **only under `#[cfg(test)]` or verify feature**, never linked into flight images.

### 2.5 Init / FDIR ownership in `flight_app`

```rust
/// Top-level flight executive: create static state once, then run cyclic schedule.
pub struct FlightExecutive {
    sensors: nasa_core::sensor::SensorSubsystem,
    actuators: nasa_core::actuator::ActuatorSubsystem,
    commands: nasa_command::CommandManager,
    telemetry: nasa_telemetry::TelemetryEncoder,
    runtime: nasa_runtime::RuntimeServices,
}

impl FlightExecutive {
    pub fn cold_start(params: FlightStartParams) -> NasaResult<Self> {
        let runtime = nasa_runtime::RuntimeServices::init(params.runtime)?;
        let sensors = nasa_core::sensor::SensorSubsystem::init(params.sensors)?;
        let actuators = nasa_core::actuator::ActuatorSubsystem::init(params.actuators)?;
        let commands = nasa_command::CommandManager::init(params.commands)?;
        let telemetry = nasa_telemetry::TelemetryEncoder::init(params.telemetry)?;
        Ok(Self {
            sensors,
            actuators,
            commands,
            telemetry,
            runtime,
        })
    }

    pub fn step(&mut self, tick: Tick) -> NasaResult<()> {
        self.runtime.pet_watchdog()?;
        self.commands.drain_and_dispatch(tick, &mut self.sensors, &mut self.actuators)?;
        self.sensors.sample(tick)?;
        self.actuators.apply_safe_outputs(tick)?;
        self.telemetry.emit_frame(tick, &self.sensors, &self.actuators)?;
        Ok(())
    }
}
```

---

## 3. Power of 10 → Rust (Full Mapping)

### Rule 1: Avoid Complex Flow Control

**NASA C**: No `goto`, `setjmp`/`longjmp`, recursion.

**Rust requirements**:

- No recursive functions on any flight call graph (including mutual recursion).
- `panic = "abort"`; no unwind-based control flow.
- No `async`/futures executors on hard real-time paths unless the executor is formally bounded, priority-aware, and approved in the safety case. Default: synchronous cyclic executive or static RTOS tasks.
- Prefer exhaustive `match` on closed enums; every arm handled; no silent `_` for command/fault enums in flight (use `_` only with documented “reject” path).
- No `longjmp`-equivalent: no catching panics to continue flight.

**Non-compliant**:
```rust
fn checksum_tree(node: &Node) -> u32 {
    node.value.wrapping_add(
        node.left.as_ref().map_or(0, |n| checksum_tree(n))
            .wrapping_add(node.right.as_ref().map_or(0, |n| checksum_tree(n))),
    )
}
```

**Compliant** (iterative, bounded stack/worklist capacity):
```rust
const MAX_NODES: usize = 128;

fn checksum_tree_iter(roots: &[NodeId], nodes: &[Node; MAX_NODES]) -> NasaResult<u32> {
    let mut work: [Option<NodeId>; MAX_NODES] = [None; MAX_NODES];
    let mut top: usize = 0;
    let mut sum: u32 = 0;
    let mut steps: usize = 0;

    for &id in roots.iter().take(MAX_NODES) {
        if top >= MAX_NODES {
            return Err(NasaError::ResourceExhausted);
        }
        work[top] = Some(id);
        top += 1;
    }

    while top > 0 && steps < MAX_NODES {
        top -= 1;
        steps += 1;
        let Some(id) = work[top] else {
            continue;
        };
        work[top] = None;
        let idx = id.as_usize();
        let Some(node) = nodes.get(idx) else {
            return Err(NasaError::Bounds);
        };
        sum = sum.wrapping_add(node.value);
        // push children with capacity checks...
    }

    if top != 0 {
        return Err(NasaError::Bounds);
    }
    Ok(sum)
}
```

### Rule 2: All Loops Must Have Fixed Upper Bounds

**Rust requirements**:

- Every `while` / `loop` / iterator consumer in flight code has a compile-time or named `const` upper bound checked each iteration.
- Prefer `for i in 0..N` with `N` const.
- Ban unbounded `loop { ... }` without a monotonic guard.
- Ban `while let Some(_) = q.pop()` without `processed < CAP`.
- Iterator adapters (`map`/`filter`/`fold`) only over fixed arrays/slices with known max length.

**Non-compliant**:
```rust
fn drain_all(q: &mut Queue) {
    while let Some(item) = q.pop() {
        handle(item); // unbounded if producer keeps filling
    }
}
```

**Compliant**:
```rust
const MAX_DRAIN: usize = 32;

fn drain_bounded(q: &mut Queue) -> NasaResult<usize> {
    let mut n = 0usize;
    while n < MAX_DRAIN {
        match q.pop() {
            None => return Ok(n),
            Some(item) => {
                handle(item)?;
                n += 1;
            }
        }
    }
    if q.peek().is_some() {
        return Err(NasaError::ResourceExhausted);
    }
    Ok(n)
}
```

### Rule 3: Avoid Dynamic Memory Allocation

**Rust requirements**:

- Flight: `no_std` and **no `alloc` crate**.
- Forbidden on flight paths: `Vec`, `String`, `Box`, `Rc`, `Arc`, `HashMap`, `BTreeMap`, `format!`, heap-backed `cow`, global allocator use.
- Allowed: `[T; N]`, `&[T]`, `&mut [T]`, `heapless` fixed-capacity types (if dependency approved), project static pools, stack arrays.
- All capacities sized at design time with resource margins (see §7).

**Non-compliant**:
```rust
fn build_frame(parts: &[&[u8]]) -> Vec<u8> {
    let mut v = Vec::new();
    for p in parts {
        v.extend_from_slice(p);
    }
    v
}
```

**Compliant**:
```rust
const FRAME_CAP: usize = 512;

fn build_frame(parts: &[&[u8]], out: &mut [u8; FRAME_CAP]) -> NasaResult<usize> {
    let mut used = 0usize;
    let mut i = 0usize;
    const MAX_PARTS: usize = 16;
    while i < parts.len() && i < MAX_PARTS {
        let part = parts[i];
        let need = used.checked_add(part.len()).ok_or(NasaError::Bounds)?;
        if need > FRAME_CAP {
            return Err(NasaError::ResourceExhausted);
        }
        out[used..need].copy_from_slice(part);
        used = need;
        i += 1;
    }
    if parts.len() > MAX_PARTS {
        return Err(NasaError::Bounds);
    }
    Ok(used)
}
```

### Rule 4: No Function Calls with More Than 2 Arguments

**Rust requirements**:

- Public flight functions/methods: at most two parameters excluding lifetime elision artifacts.
- `self` / `&self` / `&mut self` counts as one parameter.
- Bundle inputs into `*Params` / `*Config` / `*Command` structs.
- Avoid “options bag” with 20 `Option` fields; use staged builders only at init, producing a validated struct.

**Compliant**:
```rust
pub struct SensorReadParams {
    pub sensor_id: SensorId,
    pub timeout_ms: u16,
    pub gain: GainCode,
}

pub fn read_sensor(ctx: &mut SensorCtx, params: SensorReadParams) -> NasaResult<Sample> {
    ctx.read(params)
}
```

### Rule 5: Avoid Pointer Dereferencing More Than 2 Levels

**Rust requirements**:

- Prefer owned values and references; at most one level of indirection in core APIs (`&T`, `&mut T`).
- Raw pointers (`*const T`, `*mut T`) only in `nasa_ffi` / register MMIO wrappers.
- Never expose `*mut *mut T` to core.
- No pointer-to-pointer chains for “arrays of buffers”; use indices into static pools instead.

**Index-into-pool pattern (preferred over pointer graphs)**:
```rust
pub struct BufferId(u16);

pub struct BufferTable<const N: usize> {
    data: [[u8; 256]; N],
    in_use: [bool; N],
}

impl<const N: usize> BufferTable<N> {
    pub fn get_mut(&mut self, id: BufferId) -> NasaResult<&mut [u8; 256]> {
        let i = id.0 as usize;
        if i >= N || !self.in_use[i] {
            return Err(NasaError::InvalidParameter);
        }
        self.data.get_mut(i).ok_or(NasaError::Bounds)
    }
}
```

### Rule 6: Declaration Discipline

**NASA C**: Declare variables at top of scope.

**Rust safety intent**: analyzable lifetimes, no surprise shadowing, definite initialization.

- Prefer immutable bindings; minimize `let mut` span.
- Ban confusing shadowing in flight modules (`let x = ...; let x = ...;`) except explicit newtype transitions at API edges.
- No `MaybeUninit` outside audited pool/HAL modules.
- Keep functions short enough that locals remain reviewable (see readability §14).

### Rule 7: Single Return Point (analyzability)

**NASA C**: One `return` per function.

**Rust adaptation** (match intent, not C syntax fetish):

- Validation-only functions may early-`return Err` when there is no partial mutation.
- Functions that mutate state use either:
  - RAII/`Drop` guards so early `?` cannot leave inconsistent state, or
  - A single terminal `status: NasaResult<()>` assignment pattern.
- Crate-level choice must be documented; do not mix styles inside one module.

```rust
fn apply_mode(ctx: &mut ModeCtx, mode: Mode) -> NasaResult<()> {
    let mut status = Ok(());
    if !mode.is_allowed(ctx.phase) {
        status = Err(NasaError::InvalidParameter);
    } else if ctx.fault_latched {
        status = Err(NasaError::FaultLatched);
    } else {
        ctx.current = mode;
        status = ctx.reconfigure();
    }
    status
}
```

### Rule 8: No Preprocessor Directive Sprawl

**Rust requirements**:

- Mission constants: `pub const` / `const fn`, not macro redefinitions.
- Declarative macros only for reviewed boilerplate (e.g., register field accessors); expanded form must be certifiable.
- Procedural macros: banned on flight crates unless vendor-approved and output reviewed.
- `#[cfg]` / features: confined to BSP/HAL; `nasa_core` stays cfg-clean.
- No `include_str!`-driven behavior switches for flight logic.

### Rule 9: No Assignments in Expressions

Rust prevents C’s `if (x = y)`. Still required:

- Do not invent macros that assign and yield in conditions.
- Side-effecting calls belong in statements before the condition when timing/review matters.

**Non-compliant style**:
```rust
while read_status(&mut dev)?.is_busy() { /* ... */ }
```

**Compliant style**:
```rust
let mut spins = 0u32;
const MAX_SPINS: u32 = 1000;
let mut status = read_status(&mut dev)?;
while status.is_busy() && spins < MAX_SPINS {
    status = read_status(&mut dev)?;
    spins += 1;
}
if status.is_busy() {
    return Err(NasaError::Timeout);
}
```

### Rule 10: No Multiple Assignments / Chained Side Effects

- One mutation per statement in flight code.
- No `a = b = c` equivalents via tuples for state updates when fault handling is involved.
- Explicit field writes on state structs.

---

## 4. Types, Newtypes, and Units

NASA C leans on typedefs and explicit widths. Rust must go further:

```rust
#![no_std]
#![forbid(unsafe_code)]

#[derive(Copy, Clone, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct SensorId(u16);

#[derive(Copy, Clone, Debug, Eq, PartialEq)]
pub struct Milliseconds(pub u32);

#[derive(Copy, Clone, Debug, Eq, PartialEq)]
pub struct KelvinMilli(pub i32); // milli-Kelvin to avoid float in critical path if required

impl SensorId {
    pub const fn new(raw: u16) -> NasaResult<Self> {
        if raw == 0 || raw > 1024 {
            return Err(NasaError::InvalidParameter);
        }
        Ok(Self(raw))
    }

    pub const fn as_u16(self) -> u16 {
        self.0
    }
}
```

**Rules**:

- Use `u8/u16/u32/u64` explicitly; avoid architecture-dependent `usize` in wire protocols (convert at boundaries).
- Forbid silent primitive obsession for IDs, modes, and units.
- Floats (`f32`/`f64`) only where numerically justified; document NaN/Inf rejection; prefer fixed-point for control laws when certification demands.

---

## 5. Error Handling, Logging, and Fault Management

Aligned with [`error_handling_guidelines.md`](error_handling_guidelines.md).

### 5.1 Closed error taxonomy

```rust
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
#[repr(u16)]
pub enum NasaError {
    InvalidParameter = 1,
    Bounds = 2,
    Timeout = 3,
    ResourceExhausted = 4,
    FaultLatched = 5,
    Hardware = 6,
    Checksum = 7,
    Sequence = 8,
    NotReady = 9,
    Rejected = 10,
}

pub type NasaResult<T> = Result<T, NasaError>;

/// Wire/telemetry encoding for results (C ABI / ground tools).
/// Prefer `NasaResult` in Rust APIs; use this only at FFI/telemetry edges.
#[repr(u16)]
pub enum NasaStatusCode {
    Success = 0,
    // ... mirror NasaError discriminants for non-success ...
}
```

Do **not** put a `Success` variant on the error enum and return it as `Err`—that fights `Result` and mirrors a common C anti-pattern of overloaded status words without a clear Ok path.

### 5.2 Panic policy

| Mechanism | Flight | Verify/host |
|---|---|---|
| `panic!` / `unwrap` / `expect` | Denied | Allowed in tests only |
| Slice `[i]` indexing | Denied (`get`) | Tests OK |
| `unreachable!` | Denied | Tests OK |
| Overflow | `overflow-checks = true` or explicit `checked_*` | Same |
| Panic strategy | `abort` | may differ for host |

### 5.3 Structured non-allocating log ring

```rust
#[derive(Copy, Clone)]
pub enum LogLevel {
    Debug = 0,
    Info = 1,
    Warning = 2,
    Error = 3,
    Fatal = 4,
}

#[derive(Copy, Clone)]
pub struct LogEntry {
    pub timestamp_ms: u64,
    pub level: LogLevel,
    pub component_id: u16,
    pub error: NasaError,
    pub event_code: u16,
    pub context: u32,
}

pub struct LogRing<const N: usize> {
    entries: [LogEntry; N],
    head: usize,
    count: usize,
}

impl<const N: usize> LogRing<N> {
    pub const fn new() -> Self {
        Self {
            entries: [LogEntry {
                timestamp_ms: 0,
                level: LogLevel::Debug,
                component_id: 0,
                error: NasaError::InvalidParameter,
                event_code: 0,
                context: 0,
            }; N],
            head: 0,
            count: 0,
        }
    }

    pub fn record(&mut self, entry: LogEntry) {
        self.entries[self.head] = entry;
        self.head = (self.head + 1) % N;
        if self.count < N {
            self.count += 1;
        }
    }
}
```

### 5.4 Graceful degradation pattern

```rust
pub enum OperatingMode {
    Nominal,
    Degraded,
    SafeHold,
    Fault,
}

pub fn evaluate_mode(health: SystemHealth) -> OperatingMode {
    if health.critical_fault {
        OperatingMode::Fault
    } else if health.actuator_channel_loss {
        OperatingMode::SafeHold
    } else if health.sensor_degraded {
        OperatingMode::Degraded
    } else {
        OperatingMode::Nominal
    }
}
```

Never “log and continue” past critical faults without updating mode and latched fault bits.

---

## 6. Memory Architecture (Static-First)

Aligned with [`architecture_memory_guidelines.md`](architecture_memory_guidelines.md).

### 6.1 Static pool with margins

```rust
pub struct StaticPool<T, const N: usize> {
    slots: [Option<T>; N],
    high_water: usize,
}

impl<T, const N: usize> StaticPool<T, N> {
    pub const fn new() -> Self {
        Self {
            slots: [const { None }; N],
            high_water: 0,
        }
    }

    pub fn used(&self) -> usize {
        let mut n = 0usize;
        let mut i = 0usize;
        while i < N {
            if self.slots[i].is_some() {
                n += 1;
            }
            i += 1;
        }
        n
    }

    pub fn claim(&mut self, value: T) -> NasaResult<usize> {
        let mut i = 0usize;
        while i < N {
            if self.slots[i].is_none() {
                self.slots[i] = Some(value);
                let used = self.used();
                if used > self.high_water {
                    self.high_water = used;
                }
                return Ok(i);
            }
            i += 1;
        }
        Err(NasaError::ResourceExhausted)
    }

    pub fn release(&mut self, index: usize) -> NasaResult<()> {
        let slot = self.slots.get_mut(index).ok_or(NasaError::Bounds)?;
        *slot = None;
        Ok(())
    }
}
```

### 6.2 DMA / cache-aligned buffers

```rust
#[repr(align(64))]
pub struct DmaBlock {
    pub bytes: [u8; 1024],
}

pub struct DmaArena<const N: usize> {
    blocks: [DmaBlock; N],
    in_use: [bool; N],
}
```

Place arenas in dedicated linker sections via BSP (`#[link_section = ".dma_buffers"]`) when the platform requires non-cached or MPU regions—**only in HAL/BSP**, with SAFETY docs for MPU attributes.

### 6.3 `MaybeUninit` policy

Allowed solely for:

- Static pool backing before first init
- DMA receive buffers prior to device completion

Forbidden for ordinary application state. Every `assume_init` requires a SAFETY comment naming who initialized memory and when.

### 6.4 Endianness and `repr(C)` wire formats

Prefer **byte buffers + explicit encode/decode** over `#[repr(C, packed)]` for wire formats. Packed structs have unaligned field-access hazards and are easy to get wrong under Miri/review.

```rust
pub struct TelemetryHeader {
    pub sync: [u8; 2],
    pub apid: u16,
    pub length: u16,
}

pub const TELEMETRY_HEADER_BYTES: usize = 6;

pub fn encode_telemetry_header(header: &TelemetryHeader, out: &mut [u8; TELEMETRY_HEADER_BYTES]) {
    out[0] = header.sync[0];
    out[1] = header.sync[1];
    let apid = header.apid.to_be_bytes();
    out[2] = apid[0];
    out[3] = apid[1];
    let length = header.length.to_be_bytes();
    out[4] = length[0];
    out[5] = length[1];
}
```

If FFI with C demands `#[repr(C)]`, use naturally aligned layouts, explicit padding fields, and `const` size/offset assertions. Avoid `packed` unless the ABI partner requires it and unaligned access is proven safe on the target. Use explicit `_be` / `_le` helpers; never transmute native integers onto the wire.

---

## 7. Resource Management and Oversubscription

Aligned with [`resource_management_guidelines.md`](resource_management_guidelines.md).

```rust
pub struct ResourceMargins {
    pub total: u32,
    pub used: u32,
    pub warning_pct: u8,   // e.g. 70
    pub critical_pct: u8,  // e.g. 85
    pub emergency_pct: u8, // e.g. 95
}

impl ResourceMargins {
    pub fn level(&self) -> ResourceLevel {
        let pct = if self.total == 0 {
            100
        } else {
            (self.used.saturating_mul(100)) / self.total
        };
        if pct >= u32::from(self.emergency_pct) {
            ResourceLevel::Emergency
        } else if pct >= u32::from(self.critical_pct) {
            ResourceLevel::Critical
        } else if pct >= u32::from(self.warning_pct) {
            ResourceLevel::Warning
        } else {
            ResourceLevel::Nominal
        }
    }
}

pub enum ResourceLevel {
    Nominal,
    Warning,
    Critical,
    Emergency,
}
```

**Rules**:

- Size pools so Emergency is unreachable under nominal + fault-injection loads with required margin (typically ≥20% spare).
- On Warning: shed non-essential telemetry.
- On Critical: enter Degraded/SafeHold per FDIR table.
- On Emergency: latch fault, safe outputs, preserve forensic log ring.

Track: CPU duty cycle, pool high-water, queue depth high-water, stack high-water (BSP hook).

---

## 8. Concurrency and Thread Safety

Aligned with [`concurrency_thread_safety.md`](concurrency_thread_safety.md).

### 8.1 Preferred architecture

1. **Single-core cyclic executive**, or
2. **Static RTOS tasks** created at init only, with
3. **SPSC lock-free rings** for ISR → task and task → task

Avoid shared mutable object graphs. Prefer message passing of `Copy` command/event structs.

### 8.2 Bounded queue (single-threaded / cyclic executive)

The following form is correct for a **single executive context** (one task mutably owns the queue). It is **not** ISR-safe: simultaneous `try_push`/`try_pop` from interrupt and task via `&mut` is impossible, and sharing via `static mut` without atomics/critical sections is undefined.

```rust
pub struct BoundedQueue<T, const N: usize> {
    buf: [Option<T>; N],
    head: usize, // consumer
    tail: usize, // producer
}

impl<T: Copy, const N: usize> BoundedQueue<T, N> {
    pub const fn new() -> Self {
        Self {
            buf: [None; N],
            head: 0,
            tail: 0,
        }
    }

    pub fn try_push(&mut self, item: T) -> NasaResult<()> {
        let next = (self.tail + 1) % N;
        if next == self.head {
            return Err(NasaError::ResourceExhausted);
        }
        self.buf[self.tail] = Some(item);
        self.tail = next;
        Ok(())
    }

    pub fn try_pop(&mut self) -> Option<T> {
        if self.head == self.tail {
            return None;
        }
        let item = self.buf[self.head].take();
        self.head = (self.head + 1) % N;
        item
    }
}
```

### 8.3 ISR → task SPSC (accuracy requirements)

A true single-producer/single-consumer ring used from an ISR requires:

1. **Exactly one producer and one consumer** (document who)
2. **Atomic** head/tail (`AtomicUsize`) or a critical-section mutex with WCET-bounded disable time
3. **No** `&mut` shared across ISR and thread without interior mutability
4. Capacity `N` ≥ 2; one slot reserved empty to distinguish full vs empty, **or** an explicit count atomics scheme—document the chosen invariant
5. Memory ordering: typically `Release` on publish, `Acquire` on consume; justify in SAFETY comments
6. Implementation lives in `nasa_runtime` only; inventory every `unsafe` block

Do not label a single-threaded `BoundedQueue` as “lock-free SPSC” in design docs—that overclaims concurrency safety NASA reviews will reject.

### 8.4 Critical sections

- Prefer shortest possible interrupt-mask windows for shared flags/counters
- Never call into complex application logic under a critical section
- Document max mask time; include in WCET of interrupted tasks
- On multi-core (rare for many flight computers): use the platform’s approved inter-core protocol; Rust `Send` alone is insufficient

### 8.5 Lock discipline (if mutexes required)

- Fixed global lock order table; no lock acquisition outside that order.
- Bounded try-lock with timeout → `NasaError::Timeout` → FDIR reaction.
- No lock held across blocking I/O or long WCET sections.
- Priority inheritance only if RTOS provides it and analysis credits it.

### 8.6 What Rust does *not* buy you

`Send`/`Sync` prevent data races, not deadlocks, priority inversion, logical race on telemetry sequencing, or unbounded queue growth. Those remain NASA process items.

---

## 9. Real-Time and Timing

Aligned with [`real_time_timing_guidelines.md`](real_time_timing_guidelines.md).

### 9.1 Deterministic executive

```rust
pub struct ScheduleSlot {
    pub name: &'static str,
    pub period_ms: u32,
    pub wcet_budget_us: u32,
    pub handler: fn(&mut FlightExecutive, Tick) -> NasaResult<()>,
}

pub fn run_slot(exec: &mut FlightExecutive, slot: &ScheduleSlot, tick: Tick) -> NasaResult<()> {
    let start = exec.runtime.micros();
    let result = (slot.handler)(exec, tick);
    let elapsed = exec.runtime.micros().saturating_sub(start);
    if elapsed > slot.wcet_budget_us {
        exec.runtime.record_timing_overrun(slot.name, elapsed)?;
        return Err(NasaError::Timeout);
    }
    result
}
```

### 9.2 WCET rules for Rust

- No allocation, logging storms, or unbounded trait-object dispatch (`dyn`) in hot paths.
- Prefer monomorphized generics with a small, closed set of types.
- Measure on flight-representative hardware with caches in known state.
- Document compiler flags used for WCET builds (`opt-level`, LTO, target CPU).

### 9.3 Time sources

- Inject a `Clock` trait implemented by HAL; core never reads MMIO.
- Monotonic clocks only for deadlines; wall clock only for telemetry stamps.
- Reject time going backwards; latch `NasaError::Hardware` on clock faults.

---

## 10. Command Control and Data Validation

Aligned with [`command_control_guidelines.md`](command_control_guidelines.md).

```rust
#[derive(Copy, Clone, Eq, PartialEq)]
pub enum CommandStatus {
    Pending,
    Acknowledged,
    Executing,
    Completed,
    Failed,
    Rejected,
}

#[derive(Copy, Clone)]
pub struct CommandPacket {
    pub command_id: u32,
    pub timestamp: u64,
    pub priority: u8,
    pub opcode: u16,
    pub payload_len: u8,
    pub payload: [u8; 256],
    pub checksum: u32,
}

pub struct CommandManager<const Q: usize> {
    queue: [Option<CommandPacket>; Q],
    status: [CommandStatus; Q],
}

impl<const Q: usize> CommandManager<Q> {
    pub fn accept(&mut self, pkt: CommandPacket) -> NasaResult<CommandStatus> {
        if !checksum_ok(&pkt) {
            return Ok(CommandStatus::Rejected);
        }
        if !opcode_supported(pkt.opcode) {
            return Ok(CommandStatus::Rejected);
        }
        if !payload_len_valid(pkt.opcode, pkt.payload_len) {
            return Ok(CommandStatus::Rejected);
        }
        self.enqueue(pkt)?;
        Ok(CommandStatus::Acknowledged)
    }

    fn enqueue(&mut self, pkt: CommandPacket) -> NasaResult<()> {
        let mut i = 0usize;
        while i < Q {
            if self.queue[i].is_none() {
                self.queue[i] = Some(pkt);
                self.status[i] = CommandStatus::Acknowledged;
                return Ok(());
            }
            i += 1;
        }
        Err(NasaError::ResourceExhausted)
    }
}
```

**Rules**:

- Validate before mutate.
- Always ACK/reject with reason code.
- Sequence numbers and anti-replay windows for uplinks.
- Critical commands require arm/fire two-step with timeout.
- Invalid data never panics; it rejects.

---

## 11. HAL, BSP, and Processor Portability

Aligned with architecture coverage (ARM, PowerPC, x86, RISC-V).

### 11.1 HAL trait seams (implemented in `nasa_hal`, consumed as concrete types in flight)

```rust
pub trait GpioPin {
    fn set_high(&mut self) -> NasaResult<()>;
    fn set_low(&mut self) -> NasaResult<()>;
}

pub trait AdcChannel {
    fn read_raw(&mut self) -> NasaResult<u16>;
}
```

Flight builds use **concrete HAL types** (no `dyn`) for WCET. Verify builds may use mocks behind a feature that is compiled out of flight.

### 11.2 Register access (unsafe quarantine)

```rust
pub struct RegU32 {
    ptr: *mut u32,
}

impl RegU32 {
    /// SAFETY: `addr` must point to a valid MMIO register for the program lifetime.
    pub const unsafe fn new(addr: usize) -> Self {
        Self {
            ptr: addr as *mut u32,
        }
    }

    pub fn read(&self) -> u32 {
        // SAFETY: constructed only via audited new(); volatile MMIO
        unsafe { core::ptr::read_volatile(self.ptr) }
    }

    pub fn write(&self, value: u32) {
        unsafe { core::ptr::write_volatile(self.ptr, value) }
    }
}
```

### 11.3 Memory barriers / cache ops

Provide architecture-specific barrier helpers only in HAL (`dsb`/`isb`/`sync`/`mfence`), behind safe functions like `memory_fence_acquire()`. Core code never emits inline asm.

### 11.4 Stack and MPU

- Static stack sizes per task; measure high-water in HIL.
- MPU/MMU regions configured in BSP init; document in safety case.
- Guard patterns / canaries optional but recommended for debug builds; flight policy per program.

---

## 12. FFI and `unsafe` Governance

### 12.1 Inventory record (required artifact)

| ID | File | Invariant summary | Reviewer | Date | Risk |
|---|---|---|---|---|---|
| U-001 | nasa_hal/gpio.rs | MMIO ptr valid for board | … | … | Med |
| U-002 | nasa_ffi/cfe.rs | C string non-null, len < CAP | … | … | High |

### 12.2 Safe wrapper pattern

```rust
/// Copies `len` bytes from device memory into `out`.
///
/// # Safety invariants (enforced before unsafe)
/// - `ptr` non-null
/// - `len <= out.len()`
/// - device region readable for `len` bytes
pub fn copy_from_device(ptr: *const u8, len: usize, out: &mut [u8]) -> NasaResult<usize> {
    if ptr.is_null() {
        return Err(NasaError::InvalidParameter);
    }
    if len > out.len() {
        return Err(NasaError::Bounds);
    }
    // SAFETY: null/bounds checked; caller contract documents device region validity
    unsafe {
        core::ptr::copy_nonoverlapping(ptr, out.as_mut_ptr(), len);
    }
    Ok(len)
}
```

### 12.3 Forbidden without waiver

- `transmute` between unrelated types
- Lifetime extension (`mem::transmute` of references)
- Disabling rustc lint deny lists globally
- `include!` of generated code without hash pinning in CI

### 12.4 Dependency unsafe (`cargo geiger` / `cargo deny`)

- Track transitive `unsafe` and licenses.
- Prefer crates with `no_std`, minimal features, pinned versions, and mirrored sources.
- New dependency = safety review equivalent to new HAL code.

---

## 13. Aerospace Environmental Concerns in Rust

Aligned with [`aerospace_environmental_guidelines.md`](aerospace_environmental_guidelines.md).

Language memory safety ≠ radiation hardness.

**Required seams**:

1. **Memory scrub** hooks over critical static tables (ECC-aware platforms).
2. **Checksum / CRC** on configuration blocks and command windows.
3. **TMR or dual-rail** comparison points for ultimate critical booleans (mode, thruster enable)—implemented as data, not “trust the CPU once.”
4. **Watchdog pet** only after successful schedule slice validation.
5. **Brown-out / reset reason** capture in BSP, exposed as telemetry.

```rust
pub fn scrub_table(table: &mut [u32], expected_crc: u32) -> NasaResult<()> {
    let crc = crc32(table);
    if crc != expected_crc {
        return Err(NasaError::Checksum);
    }
    Ok(())
}
```

---

## 14. Style, Readability, and Modular Design

Aligned with style / enhanced readability guides.

- Modules map to subsystems (`sensor`, `actuator`, `fdir`, `telemetry`).
- Public API docs required on flight-facing items (`missing_docs` warn→deny for release).
- Comments state **invariants, fault behavior, WCET assumptions**—not narrate code.
- Cyclomatic complexity: keep flight functions small; split rather than nest.
- Naming: clear domain words; avoid abbreviations unless protocol-standard (`apid`, `wcet`).
- No hidden `static mut` without a documented owner and synchronization story; prefer executive-owned state.

---

## 15. Compiler, Toolchain, and CI Gates (JPL-aligned)

Aligned with [`jpl_coding_standards.md`](jpl_coding_standards.md) and compiler guidelines.

```bash
# Flight quality gate (illustrative) — see toolchain.md
cargo fmt --check
cargo build -p flight_app --profile flight --target <flight-triple>
cargo clippy -p nasa_core -p nasa_types -p nasa_command --profile flight -- -D warnings
cargo test -p nasa_core -p nasa_types -p nasa_command
cargo deny check
```

**Mandatory**:

- All warnings denied on flight crates
- Clippy denies listed in §2.3 and [`style_formatting.md`](style_formatting.md)
- `panic = "abort"` for flight profile
- Target CPU flags documented
- SBOM / crate versions pinned (`Cargo.lock` committed)
- Audited `unsafe` inventory (not only automated counters)

**Optional but recommended**: MIRI on pure logic tests; fuzzing of parsers/command decoders on host; stack analysis tools per target; `cargo geiger` as a **heuristic** only ([`toolchain.md`](toolchain.md)).

Do **not** delete functionality to silence warnings; fix root cause or use a one-line audited `#[allow]` with a safety note ID.

---

## 16. Testing and Verification Architecture

Aligned with [`testing_verification_guidelines.md`](testing_verification_guidelines.md) and enhanced testing docs.

| Layer | Rust approach |
|---|---|
| Unit | `nasa_core` / `nasa_command` on host with fixed vectors |
| Property | Bounded property tests over closed input domains |
| Integration | BSP mocks in `nasa_verify` only |
| Fault injection | Feature `fault-inject` compiled out of flight |
| Off-nominal | Queue full, bad checksum, clock jump, ADC stuck |
| WCET / timing | HIL measurement vs budgets |
| Coverage | Aim for certification-required coverage on core; track gaps |
| Safety tests | Mode transitions, latch/clear, watchdog timeout |

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_bad_checksum() {
        let mut mgr = CommandManager::<4>::new();
        let mut pkt = sample_packet();
        pkt.checksum ^= 0xFFFF;
        let status = mgr.accept(pkt).expect("accept returns status");
        assert_eq!(status, CommandStatus::Rejected);
    }
}
```

Note: `expect` in **tests** is allowed; flight code still denies it.

---

## 17. Industry Standards Mapping (Rust)

Aligned with [`industry_standards_integration.md`](industry_standards_integration.md).

| Standard concern | Rust architectural evidence |
|---|---|
| DO-178C objectives | Traceable requirements → modules; coverage; WCET; config control of crates |
| Determinism | No heap; bounded loops; abort panics; static schedule |
| Robustness | Closed error enum; reject paths; FDIR modes |
| Partitioning | Crate/MPU/task isolation; FFI boundary |
| Tool qualification | rustc/clippy versions pinned; evidence package |
| MISRA intent | Analyzability via forbidding cleverness; not claiming MISRA-C compliance for Rust |

Rust does not automatically satisfy DO-178C; this architecture produces **artifacts that support** a certification argument.

---

## 18. Anti-Patterns Catalog (Non-Compliant Rust)

| Anti-pattern | Why it fails NASA intent | Tag |
|---|---|---|
| `Vec` / `String` / `Box` in flight | Dynamic allocation | R-ALLOC / Rule 3 |
| `unwrap` / `expect` | Hidden abort paths | R-PANIC |
| Recursion | Unbounded stack | R-RECURSION / Rule 1 |
| Unbounded `while let` | WCET / resource | R-UNBOUNDED-ITER / Rule 2 |
| `dyn Trait` in hot path | Indirect, harder WCET | R-DYN-HOT |
| `unsafe` in core logic | Expands TCB | R-UNSAFE |
| `static mut` without sync story | Data races / review failure | R-STATIC-MUT |
| Float without NaN checks | Undefined control behavior | R-FLOAT |
| Feature cfg in core | Combinatorial certification | R-CFG-SPRAWL |
| Ignoring `Result` (`let _ = ...`) | Lost faults | R-LOST-RESULT |
| Async RT without proof | Non-deterministic scheduling | R-ASYNC-RT |

---

## 19. End-to-End Compliant Example (Sensor Path)

```rust
#![no_std]
#![forbid(unsafe_code)]

use nasa_types::{KelvinMilli, NasaError, NasaResult, SensorId};

pub struct SensorConfig {
    pub id: SensorId,
    pub min: KelvinMilli,
    pub max: KelvinMilli,
}

pub struct SensorState {
    pub last: KelvinMilli,
    pub valid: bool,
    pub fault_count: u8,
}

pub struct SensorCtx {
    pub cfg: SensorConfig,
    pub state: SensorState,
}

const MAX_FAULTS: u8 = 3;

impl SensorCtx {
    pub fn ingest_raw(&mut self, raw: u16) -> NasaResult<KelvinMilli> {
        let value = scale_raw(raw)?;
        if value.0 < self.cfg.min.0 || value.0 > self.cfg.max.0 {
            self.state.valid = false;
            self.state.fault_count = self.state.fault_count.saturating_add(1);
            if self.state.fault_count >= MAX_FAULTS {
                return Err(NasaError::FaultLatched);
            }
            return Err(NasaError::Bounds);
        }
        self.state.last = value;
        self.state.valid = true;
        self.state.fault_count = 0;
        Ok(value)
    }
}

fn scale_raw(raw: u16) -> NasaResult<KelvinMilli> {
    // deterministic fixed scaling; checked arithmetic
    let v = i32::from(raw).checked_mul(10).ok_or(NasaError::Bounds)?;
    Ok(KelvinMilli(v))
}
```

---

## 20. Compliance Checklist (Rust Flight Software)

### Architecture
- [ ] Edition 2024 workspace with layered crates as in §2
- [ ] `nasa_core` is `no_std`, no `alloc`, `forbid(unsafe_code)`
- [ ] Flight profile: `panic = "abort"`, LTO documented
- [ ] Verify/fault-inject code not in flight image
- [ ] Dependency review + `Cargo.lock` committed

### Power of 10 intent
- [ ] No recursion on flight call graphs
- [ ] All loops bounded
- [ ] No heap on flight paths
- [ ] Public APIs ≤ 2 parameters (structured params)
- [ ] Indirection limited; indices over pointer graphs
- [ ] Declaration/shadowing discipline followed
- [ ] Return/`Result` style documented and consistent
- [ ] No cfg/macro policy logic in core
- [ ] No assignment-in-expression macros
- [ ] One mutation per statement in critical state updates

### Errors / resources / timing
- [ ] Closed `NasaError`; no lost `Result`s
- [ ] No panicking indexes/`unwrap` in flight
- [ ] Static pools with margins and high-water telemetry
- [ ] Schedule slots have WCET budgets and overrun reaction
- [ ] Watchdog petted only after valid slice

### Concurrency / commands / HAL
- [ ] Static tasks; bounded SPSC; lock order table if any
- [ ] Command validate → ACK/reject → execute → complete
- [ ] `unsafe` inventoried with SAFETY comments
- [ ] Endianness explicit; `repr(C)` sizes asserted

### Assurance
- [ ] Clippy/deny/geiger gates green
- [ ] Unit + off-nominal + HIL evidence captured
- [ ] Radiation/scrub/FDIR seams present per mission
- [ ] Warnings fixed without removing functionality

---

## 21. ML Training Notes (Rust Samples)

When extending `training_data/` for Rust:

1. Reuse Power of 10 rule IDs where intent matches.
2. Add Rust-specific tags from §18 (`R-ALLOC`, `R-PANIC`, …).
3. Always pair compliant vs non-compliant snippets.
4. Score `unwrap` in flight as comparable severity to unchecked C error returns.
5. Score heap use as Rule 3 equivalent.
6. Include HAL/`unsafe` examples labeled separately from core-logic examples.
7. Include command validation and resource-exhaustion paths as first-class labels.

Suggested JSON fields (conceptual; prefer `.kdl` metadata if the pipeline allows):

```kdl
example {
  id "rust_001"
  language "rust"
  compliant #true
  rules "rule_2" "rule_3" "R-PANIC"
  notes "bounded drain; no heap; Result-handled"
}
```

---

## 22. Summary

To comply with NASA C’s safety focus in Rust you must **architect the system**—crate boundaries, allocation policy, panic policy, scheduling, command FDIR, and `unsafe` governance—so that Power of 10 properties hold by construction. The borrow checker removes entire bug classes; it does not replace bounded time/memory, explicit faults, static margins, or environmental hardening. Treat flight Rust as a safety-critical RT stack that happens to be written in Rust, not as “safe Rust” by default.
