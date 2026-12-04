// 5.4 What is new in Rust
// Example "chains" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::collections::HashMap;

fn label(note: &str) -> String {
    // let chains (Rust 1.88, edition 2024): lets and checks joined with &&
    if let Some((city, rest)) = note.split_once(':')
        && let Ok(pin) = rest.trim().parse::<u32>()
        && pin >= 100_000
    {
        format!("deliver to {city}, PIN {pin}")
    } else {
        format!("cannot read {note:?}")
    }
}

fn price(item: &str, qty: u32, offers: &HashMap<&str, u32>) -> u32 {
    match qty {
        0 => 0,
        // if let guard (Rust 1.95): this arm is used only if the item has an offer
        n if let Some(&off) = offers.get(item) => n * 50 - off,
        n => n * 50,
    }
}

fn main() {
    println!("{}", label("Pune: 411001"));
    println!("{}", label("Pune: 4110"));
    println!("{}", label("no colon here"));

    let offers = HashMap::from([("mango", 20)]);
    println!("3 mangoes: {}", price("mango", 3, &offers));
    println!("3 apples: {}", price("apple", 3, &offers));

    let sizes: [u8; _] = [10, 20, 30];   // Rust 1.89: the compiler counts the length
    println!("{} sizes", sizes.len());
}
