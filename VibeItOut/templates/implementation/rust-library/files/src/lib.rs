//! {{name}}: the public API. Everything not `pub` here is internal; the reference application
//! (`examples/reference.rs`) and the integration tests (`tests/`) see only what is exported.

use std::fmt;

/// An error from this library. Errors are typed and documented; the library never panics on input
/// and never prints or exits.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Error {
    /// The input was empty after trimming.
    Empty,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Empty => write!(f, "input is empty"),
        }
    }
}

impl std::error::Error for Error {}

/// The library's entry type. `Send + Sync`: it holds no interior mutability.
#[derive(Debug, Clone)]
pub struct {{ident}} {
    prefix: String,
}

impl {{ident}} {
    /// A value with the default prefix.
    pub fn new() -> Self {
        Self { prefix: "{{name}}".into() }
    }

    /// Describe `input`, or fail with [`Error::Empty`].
    pub fn describe(&self, input: &str) -> Result<String, Error> {
        let input = normalise(input);
        if input.is_empty() {
            return Err(Error::Empty);
        }
        Ok(format!("{}: {input}", self.prefix))
    }
}

impl Default for {{ident}} {
    fn default() -> Self {
        Self::new()
    }
}

/// Internal helper — unit-tested here, invisible to the reference app.
fn normalise(s: &str) -> &str {
    s.trim()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn normalise_trims() {
        assert_eq!(normalise("  x "), "x");
    }

    #[test]
    fn empty_input_is_an_error() {
        assert_eq!({{ident}}::new().describe(" "), Err(Error::Empty));
    }
}
