// 4.1 Command line tools
// Example "clap" from the lesson. It needs these crates in Cargo.toml: clap = { version = "4", features = ["derive"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use clap::Parser;

/// Greets someone a few times
#[derive(Parser, Debug)]
#[command(version, about)]
struct Cli {
    /// Who to greet
    name: String,

    /// How many times
    #[arg(short, long, default_value_t = 1)]
    times: u8,

    /// Use capital letters
    #[arg(long)]
    shout: bool,
}

fn main() {
    let cli = Cli::parse();          // reads env::args, checks types, prints help or errors
    for _ in 0..cli.times {
        let text = format!("Hello, {}!", cli.name);
        println!("{}", if cli.shout { text.to_uppercase() } else { text });
    }
}
