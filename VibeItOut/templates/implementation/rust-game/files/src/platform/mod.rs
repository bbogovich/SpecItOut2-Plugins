//! Platform hooks. Each platform's code lives in its own file; the shared code calls in with one
//! line, so ports stay upstream-friendly (policy impl-game).

#[cfg(target_os = "macos")]
mod macos;

/// Called once at start-up.
pub fn init() {
    #[cfg(target_os = "macos")]
    macos::init();
}
