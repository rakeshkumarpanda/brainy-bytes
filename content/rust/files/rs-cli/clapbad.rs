// 4.1 Command line tools
// Example "clapbad" from the lesson. It needs these crates in Cargo.toml: clap = { version = "4", features = ["derive"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use clap::Parser;

/// Greets someone a few times
#[derive(Parser, Debug)]
struct Cli {
    /// Who to greet
    name: String,

    /// How many times
    #[arg(short, long, default_value_t = 1)]
    times: u8,
}

fn main() {
    let cli = Cli::parse();
    println!("{cli:?}");
}
