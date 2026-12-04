// 4.2 serde: JSON, TOML and CSV
// Example "toml" from the lesson. It needs these crates in Cargo.toml: serde = { version = "1", features = ["derive"] }, toml = "0.9"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use serde::Deserialize;

#[derive(Deserialize, Debug)]
struct Config {
    title: String,
    server: Server,
    #[serde(default)]
    features: Vec<String>,
}

#[derive(Deserialize, Debug)]
struct Server {
    host: String,
    port: u16,
}

fn main() {
    let text = r#"
title = "Brainy shop"
features = ["search", "cart"]

[server]
host = "127.0.0.1"
port = 8080
"#;
    let cfg: Config = toml::from_str(text).unwrap();
    println!("{} runs on {}:{}", cfg.title, cfg.server.host, cfg.server.port);
    println!("features: {:?}", cfg.features);
    let bad = toml::from_str::<Config>("title = \"x\"\n[server]\nhost = \"a\"\nport = 99999\n");
    println!("port 99999: {}", bad.unwrap_err().message());
}
