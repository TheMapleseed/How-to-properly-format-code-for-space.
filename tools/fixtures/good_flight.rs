//! Intentionally compliant-leaning sample for nasa_check (Rust).

const MAX_COPY: usize = 32;

/// Copy up to MAX_COPY bytes into a fixed buffer.
pub fn copy_bounded(src: &[u8], dst: &mut [u8; MAX_COPY]) -> Result<usize, ()> {
    if src.len() > MAX_COPY {
        return Err(());
    }
    let mut index = 0usize;
    while index < src.len() && index < MAX_COPY {
        let Some(byte) = src.get(index) else {
            return Err(());
        };
        let Some(slot) = dst.get_mut(index) else {
            return Err(());
        };
        *slot = *byte;
        index += 1;
    }
    Ok(index)
}
