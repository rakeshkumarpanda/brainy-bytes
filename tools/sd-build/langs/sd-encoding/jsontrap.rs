//@note The usual crates for JSON are serde and serde_json. If the program reads into the same struct, nothing is lost, because the types say what to expect. Here it reads into the type Value, as a program does that does not know the data.
//@varies The id survives here, because a Value keeps whole numbers of 64 bits exactly. The tuple is a list and the names come back in the order of the alphabet, so the text is not the same. Raw bytes give no error. They become a list of numbers.
// JSON looks harmless. Four small surprises, and what each format weighs.
use serde::Serialize;
use serde_json::{Value, json};

#[derive(Serialize)]
struct Order {
    id: i64,
    price: f64,
    tags: (&'static str, &'static str),
    #[serde(rename = "7")] // a name in JSON is always a text
    seven: &'static str,
}

#[derive(Serialize)]
struct Reading {
    sensor: i32,
    at: i32,
    celsius: f32,
}

fn main() -> serde_json::Result<()> {
    let order = Order { id: 9007199254740993, price: 0.1, tags: ("new", "gift"), seven: "seven" };
    let text = serde_json::to_string(&order)?;
    println!("{text}");
    let again: Value = serde_json::from_str(&text)?;
    println!("same again? {} -> {again}", again.to_string() == text);

    // JavaScript keeps every number as a 64 bit float. We read the id in the same way.
    println!("a browser reads the id as {:.0}", again["id"].as_f64().unwrap_or_default());
    let safe: Value = serde_json::from_str(r#"{"id": "9007199254740993"}"#)?;
    println!("sent as text it is safe: {}", safe["id"]);

    println!("bytes: {}", json!({"photo": b"\x89PNG"}));

    let reading = Reading { sensor: 1201, at: 1766620800, celsius: 21.5 };
    let as_text = serde_json::to_string(&reading)?;
    // two whole numbers and a float, 4 bytes each
    let packed = [reading.sensor.to_le_bytes(), reading.at.to_le_bytes(), reading.celsius.to_le_bytes()].concat();
    let hex: Vec<String> = packed.iter().map(|byte| format!("{byte:02x}")).collect();
    println!("{} bytes as JSON, {} bytes packed: {}", as_text.len(), packed.len(), hex.join(" "));
    Ok(())
}
