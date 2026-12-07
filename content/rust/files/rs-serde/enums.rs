// 4.2 serde: JSON, TOML and CSV
// Example "enums" from the lesson. It needs these crates in Cargo.toml: serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Debug)]
#[serde(tag = "type", rename_all = "lowercase")]
enum Shape {
    Circle { r: f64 },
    Rect { w: f64, h: f64 },
}

fn main() {
    let shapes: Vec<Shape> = serde_json::from_str(r#"[
        {"type": "circle", "r": 1.0},
        {"type": "rect", "w": 2.0, "h": 3.0}
    ]"#).unwrap();
    for s in &shapes {
        let area = match s {
            Shape::Circle { r } => std::f64::consts::PI * r * r,
            Shape::Rect { w, h } => w * h,
        };
        println!("{s:?} has area {area:.2}");
    }
    println!("{}", serde_json::to_string(&shapes[1]).unwrap());
}
