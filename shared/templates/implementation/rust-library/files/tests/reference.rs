//! Integration tests: the public API exactly as the reference application uses it (no internals).

use {{pkg}}::{Error, {{ident}}};

#[test]
fn reference_usage_works() {
    let text = {{ident}}::new().describe("reference").unwrap();
    assert!(text.ends_with("reference"));
}

#[test]
fn errors_are_typed() {
    assert_eq!({{ident}}::new().describe(""), Err(Error::Empty));
}
