# NASA-Aligned Rust Readability and Maintainability

## Overview

This guide mirrors [`../c-rules/enhanced_code_readability.md`](../c-rules/enhanced_code_readability.md) for Rust. Safety-critical code must remain readable for independent review years after authoring. Formatting mechanics live in [`style_formatting.md`](style_formatting.md); this document covers **structure, modularity, naming depth, and comment discipline** that keep flight Rust as reviewable as NASA C. Index: [`README.rst`](README.rst).

---

## 1. Consistent Indentation and Layout

### Requirements

- Only `rustfmt`-produced layout ships (see locked `rustfmt.toml` in [`style_formatting.md`](style_formatting.md))
- 4 spaces; no tabs
- Max width 100 columns
- One blank line between functions; no multi-blank-line padding
- Match arms and error paths vertically aligned by rustfmt—do not hand-align with extra spaces

### Compliant shape

```rust
pub fn process_sensor_data(
    ctx: &mut SensorProcessingCtx,
    sensor_data: SensorMeasurement,
) -> NasaResult<()> {
    if !sensor_data.is_structurally_valid() {
        return Err(NasaError::InvalidParameter);
    }

    if sensor_data.sensor_identifier.as_u16() as usize >= MAXIMUM_SENSOR_COUNT {
        return Err(NasaError::InvalidParameter);
    }

    if sensor_data.temperature_milli_k < MINIMUM_TEMPERATURE_MILLI_K
        || sensor_data.temperature_milli_k > MAXIMUM_TEMPERATURE_MILLI_K
    {
        return Err(NasaError::Bounds);
    }

    store_sensor_data(ctx, sensor_data)?;
    update_sensor_statistics(ctx, sensor_data.sensor_identifier)?;

    if should_send_telemetry(ctx, sensor_data.sensor_identifier) {
        send_sensor_telemetry(ctx, sensor_data)?;
    }

    Ok(())
}
```

### Non-compliant shape

- Dense one-line functions with nested closures hiding bounds  
- Manual column alignment of `=` or comments  
- Mixing tabs and spaces  
- Inconsistent brace placement (rustfmt drift ignored)

---

## 2. Meaningful Naming (Depth Requirement)

Rust community style allows short names in small scopes. **NASA-aligned Rust does not** for flight state, APIs, or anything crossing a function boundary.

| Category | Compliant | Non-compliant |
|---|---|---|
| Measurement fields | `temperature_celsius_milli`, `pressure_kilopascals_milli` | `temp`, `p` |
| Flags | `is_data_valid`, `has_fault_latched` | `flag`, `ok` |
| IDs | `sensor_identifier`, `command_sequence_number` | `id`, `seq` |
| Functions | `initialize_sensor_subsystem` | `init`, `start` |
| Modes | `SystemOperationalMode::Degraded` | `Mode::D` |

Preserve units in names when values are scaled integers (`_milli_k`, `_microseconds`).

---

## 3. Modular Design

### Crate / module rules

1. One subsystem per module (`sensor`, `actuator`, `telemetry`, `fdir`)  
2. No “god” `utils` module—name the actual capability (`crc32`, `bounds_check`)  
3. Core logic modules must not import HAL register types  
4. Public surface of a module is small; keep helpers private  

### Dependency direction for readability

```
flight_app → nasa_command / nasa_telemetry / nasa_core → nasa_types
flight_app → nasa_runtime → nasa_hal → (MMIO)
```

Reviewers should open one module and understand its imports without chasing cycles.

### Size guidelines

| Unit | Prefer | Split when |
|---|---|---|
| Function | ≤ 50 lines | Multiple responsibilities or deep nesting |
| File | ≤ ~400 lines of flight logic | Distinct types/state machines emerge |
| `match` | One screen | Arms deserve helper functions |

---

## 4. Comment and Documentation Quality

### Module banner

```rust
//! Sensor measurement validation and latch handling.
//!
//! This module performs bounds checks and fault counting only.
//! It does not read ADC hardware (see `nasa_hal`) and does not
//! allocate. Fault latch policy: REQ-FDIR-SENSOR-03.
```

### When to comment inside functions

- Non-obvious bound derivation  
- Order-of-operations required by hardware or protocol  
- Intentional saturation vs checked failure  
- Cross-reference to requirements  

### Comment anti-patterns

```rust
// Bad: restates code
sensor_index += 1; // increment sensor_index

// Good: states policy
sensor_index += 1; // Cap enforced by MAXIMUM_SENSOR_COUNT in loop condition (WCET).
```

---

## 5. Control Structure Readability

### Prefer readable validation blocks

Match NASA C’s “check, return error, then happy path” layout so reviewers see all rejection reasons first.

### Switch/match formatting

```rust
pub fn handle_system_command(command_id: SystemCommand) -> NasaResult<()> {
    match command_id {
        SystemCommand::Status => get_system_status(),
        SystemCommand::SensorRead => read_all_sensors(),
        SystemCommand::ActuatorControl => control_actuators(),
        SystemCommand::TelemetrySend => send_telemetry_data(),
        SystemCommand::Reset => reset_system(),
    }
}
```

Leave a blank line before `Ok(())` / final return only when it improves separation of “checks” vs “effects”; otherwise follow rustfmt.

### Loop readability

Name the bound const at the call site’s module; keep the loop body a single abstraction (`process_one_sensor`) when the body would exceed ~15 lines.

---

## 6. Error-Handling Readability

Make fault policy visible:

```rust
pub fn read_with_degradation(ctx: &mut BusCtx) -> NasaResult<Sample> {
    match read_primary(ctx) {
        Ok(sample) => Ok(sample),
        Err(NasaError::Timeout) => {
            ctx.enter_degraded_sensor_path();
            read_secondary(ctx)
        }
        Err(NasaError::Hardware) => {
            ctx.latch_safe_hold();
            Err(NasaError::Hardware)
        }
        Err(other) => Err(other),
    }
}
```

Avoid:

- `.ok()` discarding errors  
- `.map_err(|_| NasaError::Hardware)` without logging/context when variants matter  
- Deep `?` chains across four helpers with different error meanings and no docs  

---

## 7. Data Structure Readability

Use explicit structs over tuples for anything with ≥3 fields or any units:

**Non-compliant**: `fn f(x: (u16, i32, i32, bool))`  
**Compliant**:

```rust
pub struct SensorMeasurement {
    pub sensor_identifier: SensorIdentifier,
    pub temperature_milli_k: i32,
    pub pressure_pascal: i32,
    pub is_data_valid: bool,
}
```

Derive only what you need (`Copy`, `Clone`, `Debug`, `Eq`). Avoid `Default` on types where zero is not a safe operational value unless `Default` documents a safe idle state.

---

## 8. Maintainability Practices

| Practice | Requirement |
|---|---|
| Dead code | Remove or gate with cfg; no commented-out blocks in flight |
| Feature flags | Not used to fork core logic readability; BSP only |
| Versioning | API changes update rustdoc and checklist evidence |
| Consistency | Same error-handling pattern within a crate |
| Review diffs | rustfmt so diffs show logic, not spaces |

---

## 9. Readability Checklist

- [ ] rustfmt-clean; 4-space indentation  
- [ ] Descriptive names with units where scaled  
- [ ] Module docs describe responsibility and non-goals  
- [ ] Functions ≤ 50 lines; files not monoliths  
- [ ] Validation separated visually from effects  
- [ ] Exhaustive or explicit-reject matches  
- [ ] Structs instead of opaque tuples  
- [ ] No discarded results; FDIR branches readable  
- [ ] No dead/commented-out flight code  

---

## Summary

Readability in NASA-aligned Rust is the same mission as in NASA C: a qualified outsider can audit control flow, bounds, and faults quickly. Use rustfmt for sameness; use naming, modularity, and explicit `Result` paths for meaning.
