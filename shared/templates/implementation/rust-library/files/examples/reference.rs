//! The reference application: uses {{name}} exactly as an application would, through the public
//! API only. Each requirement's main use is illustrated here (policy impl-library).

use {{pkg}}::{{ident}};

fn main() {
    let lib = {{ident}}::new();
    match lib.describe("reference") {
        Ok(text) => println!("{text}"),
        Err(e) => {
            eprintln!("error: {e}");
            std::process::exit(1);
        }
    }
}
