// 4.2 serde: JSON, TOML and CSV
// Example "attrs" from the lesson. It needs these crates in Cargo.toml: serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Debug)]
#[serde(rename_all = "camelCase")]
struct Order {
    order_id: u32,
    customer_name: String,
    #[serde(default)]                                   // missing in JSON: use 0
    tip_amount: u32,
    #[serde(skip_serializing_if = "Option::is_none")]   // leave it out when None
    coupon: Option<String>,
    #[serde(rename = "items")]
    lines: Vec<String>,
}

fn main() {
    let o: Order = serde_json::from_str(r#"{"orderId": 7, "customerName": "Meera", "items": ["dosa", "tea"]}"#).unwrap();
    println!("{o:?}");
    println!("{}", serde_json::to_string(&o).unwrap());
}
