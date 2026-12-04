// 4.1 Command line tools
// Example "exitcode" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fs;
use std::process::ExitCode;

fn main() -> ExitCode {
    match fs::read_to_string("settings.toml") {
        Ok(text) => {
            println!("loaded {} bytes", text.len());
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("error: cannot open settings.toml: {e}");
            ExitCode::from(2)               // scripts and CI can check this number
        }
    }
}
