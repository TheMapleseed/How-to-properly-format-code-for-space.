//! Intentionally NASA P10-compliant sample for nasa_check (Rust).

/// Maximum bytes copied by [`copy_bounded`].
pub const MAX_COPY: usize = 32;

/// Copy up to [`MAX_COPY`] bytes into a fixed buffer.
///
/// # Errors
/// Returns `Err(())` if `src` exceeds [`MAX_COPY`].
///
/// # Panics
/// Does not panic.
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
        index = index.saturating_add(1);
    }
    Ok(index)
}

/// Poll parameters for [`poll_flag`].
pub struct PollParams {
    /// Maximum spins before timeout.
    pub max_spins: u32,
}

/// Bounded poll using a named maximum from [`PollParams`].
///
/// # Errors
/// Returns `Err(())` on timeout.
///
/// # Panics
/// Does not panic.
pub fn poll_flag(ready: &bool, params: PollParams) -> Result<(), ()> {
    let mut spins = 0u32;
    while !*ready {
        if spins >= params.max_spins {
            return Err(());
        }
        spins = spins.saturating_add(1);
    }
    Ok(())
}
