// 1.6 Error handling: panic and Result
// Example "thiserr" from the lesson. It needs these crates in Cargo.toml: thiserror = "2", anyhow = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use anyhow::{Context, Result};
use thiserror::Error;

#[derive(Debug, Error)]
enum ConfigError {
    #[error("missing key {0}")]
    Missing(String),
    #[error("bad number for {key}")]
    BadNumber { key: String, source: std::num::ParseIntError },
}

fn get_port(text: &str) -> std::result::Result<u16, ConfigError> {
    let line = text
        .lines()
        .find(|l| l.starts_with("port="))
        .ok_or_else(|| ConfigError::Missing("port".into()))?;
    line[5..].parse().map_err(|source| ConfigError::BadNumber { key: "port".into(), source })
}

fn start(text: &str) -> Result<u16> {
    let port = get_port(text).context("could not read the server settings")?;
    Ok(port)
}

fn main() {
    println!("{:?}", start("host=local\nport=8080"));
    for bad in ["host=local", "port=80x"] {
        if let Err(e) = start(bad) {
            println!("error: {e:#}");
        }
    }
}
