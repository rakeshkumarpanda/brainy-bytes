// 4.2 serde: JSON, TOML and CSV
// Example "errors" from the lesson. It needs these crates in Cargo.toml: serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use serde::Deserialize;

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
struct Sensor {
    id: u32,
    celsius: f64,
}

fn main() {
    let inputs = [
        r#"{"id": 1, "celsius": 21.5}"#,
        r#"{"id": 2}"#,
        r#"{"id": "three", "celsius": 20.0}"#,
        r#"{"id": 4, "celsius": 19.0, "colour": "red"}"#,
        r#"{"id": 5, "celsius": 18.0"#,
    ];
    for text in inputs {
        match serde_json::from_str::<Sensor>(text) {
            Ok(s) => println!("ok: {s:?}"),
            Err(e) => println!("error: {e}"),
        }
    }
}
