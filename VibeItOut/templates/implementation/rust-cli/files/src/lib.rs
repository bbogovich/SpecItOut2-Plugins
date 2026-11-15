//! {{name}} core: argument interpretation and the operations themselves. No I/O, no process exit —
//! `main.rs` is the adapter that prints and exits (policy impl-headless).

use serde_json::{json, Value};

pub const USAGE: &str = "usage: {{lower}} <command> [options]\n\ncommands:\n  greet --name NAME   print a greeting as JSON\n\noptions:\n  -h, --help          show this help\n  -V, --version       show the version";

/// The outcome of a failed invocation; the adapter maps it to an exit code.
#[derive(Debug, PartialEq, Eq)]
pub enum CliError {
    /// Bad arguments: exit 2.
    Usage(String),
    /// The operation failed: exit 1.
    Failed(String),
}

impl CliError {
    pub fn exit_code(&self) -> i32 {
        match self {
            CliError::Usage(_) => 2,
            CliError::Failed(_) => 1,
        }
    }

    pub fn to_json(&self) -> Value {
        match self {
            CliError::Usage(m) | CliError::Failed(m) => json!({ "error": m }),
        }
    }
}

/// What the adapter should print on success.
#[derive(Debug, PartialEq)]
pub enum Output {
    Json(Value),
    Text(String),
}

/// Interpret the arguments (without the program name) and run the command.
pub fn run(args: &[String]) -> Result<Output, CliError> {
    let mut it = args.iter().map(String::as_str);
    match it.next() {
        None | Some("-h") | Some("--help") => Ok(Output::Text(USAGE.to_string())),
        Some("-V") | Some("--version") => Ok(Output::Text(env!("CARGO_PKG_VERSION").to_string())),
        Some("greet") => {
            let mut name = None;
            while let Some(a) = it.next() {
                match a {
                    "--name" => name = it.next().map(str::to_string),
                    other => return Err(CliError::Usage(format!("unknown option {other}"))),
                }
            }
            let name = name.ok_or_else(|| CliError::Usage("greet needs --name NAME".into()))?;
            greet(&name).map(Output::Json)
        }
        Some(other) => Err(CliError::Usage(format!("unknown command {other}"))),
    }
}

/// The domain operation: pure, so it is unit-tested directly.
pub fn greet(name: &str) -> Result<Value, CliError> {
    let name = name.trim();
    if name.is_empty() {
        return Err(CliError::Failed("name is empty".into()));
    }
    Ok(json!({ "greeting": format!("Hello, {name}") }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn args(a: &[&str]) -> Vec<String> {
        a.iter().map(|s| s.to_string()).collect()
    }

    #[test]
    fn greets_by_name() {
        assert_eq!(
            run(&args(&["greet", "--name", "Ada"])),
            Ok(Output::Json(json!({"greeting": "Hello, Ada"})))
        );
    }

    #[test]
    fn missing_name_is_a_usage_error() {
        assert_eq!(run(&args(&["greet"])).unwrap_err().exit_code(), 2);
    }

    #[test]
    fn blank_name_fails() {
        assert_eq!(greet("  ").unwrap_err().exit_code(), 1);
    }
}
