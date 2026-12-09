//! Intentionally non-compliant sample for nasa_check (Rust).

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
