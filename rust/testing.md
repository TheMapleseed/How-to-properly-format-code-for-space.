# NASA-Aligned Rust Testing and Verification

## Overview

Peer to [`../c-rules/testing_verification_guidelines.md`](../c-rules/testing_verification_guidelines.md) and [`../c-rules/enhanced_testing_verification.md`](../c-rules/enhanced_testing_verification.md). Architecture sketches a matrix; this document expands **how** to test NASA-aligned Rust without weakening flight builds.

Index: [`README.rst`](README.rst).

---

## 1. Separation: flight image vs verify

| Artifact | May use | Must not |
|---|---|---|
| Flight binary / flight libs | `no_std`, fixed buffers, `NasaResult` | `std`, heap, `unwrap` in non-test code, fault-inject feature |
| Host unit tests (`#[cfg(test)]`) | `std`, `unwrap` for asserts | Change flight function bodies to be test-only via cfg spaghetti |
| `nasa_verify` crate | Mocks, HIL harness, injection | Be a dependency of `flight_app` |

Feature `fault-inject` compiles **out** of flight profiles (never default).

---

## 2. Unit testing (`nasa_core`, `nasa_command`, `nasa_types`)

Requirements:

* Fixed input vectors with expected `Ok`/`Err` variants  
* Boundary values (min, max, min−ε, max+ε for scaled ints)  
* Exhaustion paths (pool full, queue full, max drain)  
* Checksum / reject paths for commands  

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn temperature_below_minimum_returns_bounds() {
        let mut ctx = SensorCtx::test_stub();
        let measurement = SensorMeasurement {
            sensor_identifier: SensorIdentifier::new(1).unwrap(),
            temperature_milli_k: MINIMUM_TEMPERATURE_MILLI_K - 1,
            pressure_pascal: 101_325,
            is_data_valid: true,
        };
        let result = ctx.ingest_raw_from_measurement(measurement);
        assert_eq!(result, Err(NasaError::Bounds));
    }
}
```

Prefer `assert_eq!` on `Err` variants over `unwrap_err` chains for clarity in assurance reviews.

---

## 3. Property and combinatorial tests

* Use **bounded** domains (not infinite fuzz alone) for certification-friendly evidence  
* Fuzz parsers/decoders on host with corpus + memory limits; never link libFuzzer into flight  
* Enumerate opcode tables; assert every known opcode has a test and unknown opcodes reject  

---

## 4. Integration and HAL seams

* Verify builds may substitute a mock HAL behind a trait **only when the flight build uses a concrete type** (no `dyn` in flight hot path)  
* Integration tests: init → command accept → sample → telemetry encode → safe shutdown  
* Do not `#[cfg(test)]` away safety checks inside flight functions  

---

## 5. Off-nominal and fault injection

Minimum off-nominal set (mirrors NASA enhanced testing intent):

| Case | Expected |
|---|---|
| Bad checksum | Reject / `NasaError::Checksum` |
| Opcode unknown | Reject |
| Queue / pool exhausted | `ResourceExhausted` + FDIR mode effect |
| Clock jump / timeout | `Timeout` + degradation policy |
| Repeated out-of-range sensor | Fault latch after N |
| WCET overrun flag | Timing error path / safe outputs |
| Panic in test double of HAL | Flight code still returns `Hardware`—never panics |

Injection API example (verify only):

```rust
#[cfg(feature = "fault-inject")]
pub fn inject_adc_stuck(channel: u16) { /* ... */ }
```

---

## 6. Coverage and structural evidence

* Collect line/region coverage on `nasa_core` / `nasa_command` on host  
* For higher assurance levels, plan MC/DC-style intent on logic that implements requirements—Rust tooling support varies; **do not claim MC/DC** unless the measurement method is documented and accepted by the assurance authority  
* Track uncovered fault paths explicitly (wishlist → test)  

---

## 7. Timing / WCET verification

* Measure on representative hardware with flight optimization settings ([`toolchain.md`](toolchain.md))  
* Budgets live beside schedule slots ([`architecture.md`](architecture.md) §9)  
* CI can gate **host** timing smoke tests; flight WCET remains HIL/lab evidence  

---

## 8. Concurrency tests

* Single-threaded queue tests: fill, drain, wrap, exhaust  
* ISR/SPSC: need either instruction-level model, HIL with interrupt storm, or verified model—unit tests alone do not prove lock-free correctness  
* Deadlock: if mutexes exist, script ordered acquisition tests and reverse-order failure detection where feasible  

---

## 9. Testing checklist

- [ ] Core/command unit tests cover Ok and each Err variant used  
- [ ] Bounds and resource exhaustion tested  
- [ ] Fault-inject feature not in flight image  
- [ ] Integration path test exists on verify  
- [ ] Off-nominal list covered or waived with rationale  
- [ ] Coverage artifacts retained for release  
- [ ] WCET/HIL evidence referenced from release record  
- [ ] No flight code uses `unwrap` outside `#[cfg(test)]`  

---

## Summary

Testing NASA-aligned Rust means proving the same classes of behavior NASA demands of C—bounds, rejects, degradation, timing—while keeping verify power out of the flight binary.
