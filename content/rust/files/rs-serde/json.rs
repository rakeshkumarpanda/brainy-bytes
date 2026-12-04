// 4.2 serde: JSON, TOML and CSV
// Example "json" from the lesson. It needs these crates in Cargo.toml: serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Debug)]
struct Student {
    name: String,
    age: u8,
    marks: Vec<u32>,
}

fn main() -> Result<(), serde_json::Error> {
    let s = Student { name: "Asha".into(), age: 12, marks: vec![91, 78, 85] };
    let text = serde_json::to_string(&s)?;             // Rust value to JSON text
    println!("{text}");
    println!("{}", serde_json::to_string_pretty(&s)?);

    let back: Student = serde_json::from_str(r#"{"name":"Ravi","age":13,"marks":[66,72]}"#)?;
    println!("{back:?}");                              // JSON text to a Rust value
    println!("average: {}", back.marks.iter().sum::<u32>() / back.marks.len() as u32);
    Ok(())
}
