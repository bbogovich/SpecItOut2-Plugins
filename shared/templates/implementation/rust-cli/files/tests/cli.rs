//! End-to-end: run the built binary as a user would.

use std::process::Command;

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_{{lower}}"))
}

#[test]
fn greet_prints_json_and_exits_zero() {
    let out = bin().args(["greet", "--name", "Ada"]).output().unwrap();
    assert!(out.status.success());
    let v: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
    assert_eq!(v["greeting"], "Hello, Ada");
}

#[test]
fn unknown_command_exits_two_with_json_error() {
    let out = bin().arg("nope").output().unwrap();
    assert_eq!(out.status.code(), Some(2));
    let v: serde_json::Value = serde_json::from_slice(&out.stderr).unwrap();
    assert!(v["error"].as_str().unwrap().contains("nope"));
}
