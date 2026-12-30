// 7.7 Compute, autoscaling and cost
// Program "bytes" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add flate2 in it.
// Save the file as src/main.rs and run it with cargo run.

// What one answer costs on its way, before and after packing it.
use flate2::{Compression, write::GzEncoder};
use std::io::{self, Write};

const PER_MONTH: f64 = 50_000_000.0; // answers per month
const OUT: f64 = 0.09; // dollars per GB, AWS N. Virginia, 25 December 2026
const NAT: f64 = 0.045;
const ZONES: f64 = 0.02;

/// Sixty orders as JSON.
fn orders(one: impl Fn(u32) -> String) -> String {
    let rows: Vec<String> = (0..60).map(one).collect();
    format!("[{}]", rows.join(", "))
}

fn gzip(text: &str) -> io::Result<Vec<u8>> {
    let mut packed = GzEncoder::new(Vec::new(), Compression::best());
    packed.write_all(text.as_bytes())?;
    packed.finish()
}

fn main() -> io::Result<()> {
    let plain = orders(|i| {
        let (id, cents) = (100000 + i, 1999 + i * 7);
        format!(r#"{{"order_id": {id}, "status": "delivered", "city": "Pune", "total_cents": {cents}}}"#)
    });
    // what the list on the phone really shows
    let small = orders(|i| format!(r#"{{"order_id": {}, "status": "delivered"}}"#, 100000 + i));

    let sizes = [
        ("everything, plain", plain.len()),
        ("everything, gzip", gzip(&plain)?.len()),
        ("two fields, gzip", gzip(&small)?.len()),
    ];
    for (name, size) in sizes {
        let gb = size as f64 * PER_MONTH / 1e9;
        let (kb, dollars) = (size as f64 / 1000.0, gb * OUT);
        println!("{name}: about {kb:.1} KB, {gb:.0} GB per month, to the internet {dollars:.0} dollars");
    }
    let gb = plain.len() as f64 * PER_MONTH / 1e9;
    println!("the plain one through a NAT gateway and between two zones as well: {:.0} dollars", gb * (OUT + NAT + ZONES));
    Ok(())
}
