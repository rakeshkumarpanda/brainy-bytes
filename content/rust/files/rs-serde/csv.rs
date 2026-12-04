// 4.2 serde: JSON, TOML and CSV
// Example "csv" from the lesson. It needs these crates in Cargo.toml: serde = { version = "1", features = ["derive"] }, csv = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use serde::Deserialize;

#[derive(Deserialize, Debug)]
struct Sale {
    item: String,
    qty: u32,
    price: f64,
}

fn main() -> Result<(), csv::Error> {
    let data = "item,qty,price\npen,3,10.5\nbook,1,250\n\"bag, blue\",2,499.99\n";
    let mut rdr = csv::Reader::from_reader(data.as_bytes());
    let mut total = 0.0;
    for row in rdr.deserialize() {
        let s: Sale = row?;
        println!("{:<10} {} x {:>7.2}", s.item, s.qty, s.price);
        total += s.qty as f64 * s.price;
    }
    println!("total: {total:.2}");
    Ok(())
}
