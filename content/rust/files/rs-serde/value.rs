// 4.2 serde: JSON, TOML and CSV
// Example "value" from the lesson. It needs these crates in Cargo.toml: serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use serde_json::{json, Value};

fn main() {
    let reply: Value = serde_json::from_str(r#"
        {"city": "Pune", "temps": [24, 27, 22], "wind": {"kmh": 11}}
    "#).unwrap();
    println!("city: {}", reply["city"]);
    println!("second temp: {}", reply["temps"][1]);
    println!("wind: {} km/h", reply["wind"]["kmh"]);
    println!("missing key gives: {}", reply["rain"]);
    let made = json!({ "ok": true, "count": 3, "tags": ["new", "sale"] });
    println!("{made}");
}
