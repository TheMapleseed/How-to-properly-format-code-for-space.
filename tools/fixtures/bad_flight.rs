//! Intentionally non-compliant sample for nasa_check (Rust P10 parity).

pub fn factorial(n: u32) -> u32 {
    if n <= 1 {
        return 1;
    }
    n * factorial(n - 1)
}

pub fn grow(items: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    for item in items {
        out.push(*item);
    }
    out
}

pub fn spin_forever() {
    loop {
        // no MAX bound
    }
}

pub fn boom(x: Option<i32>) -> i32 {
    x.unwrap()
}

pub fn too_many(a: u32, b: u32, c: u32, d: u32) -> u32 {
    a + b + c + d
}

pub fn sneaky_std() {
    use std::collections::HashMap;
    let _map: HashMap<u32, u32> = HashMap::new();
}
