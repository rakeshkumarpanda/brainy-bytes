// 8.4 Collaborative editing and offline sync
// Program "estimate" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 estimate.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Editing together in numbers: whole documents against small changes.
const OPEN_DOCS: u64 = 2_000_000; // open in the busy hour
const PEOPLE: u64 = 3_000_000; // looking at them, 1.5 for each document
const TYPING: u64 = PEOPLE / 10; // really typing in this moment
const BUNDLES: u64 = 2; // each of them sends 2 bundles of keystrokes per second
const DOC: u64 = 100_000; // bytes
const CHANGE: u64 = 100;

/// Writes 600000 as 600,000.
fn thousands(n: u64) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() {
    let changes = TYPING * BUNDLES;
    println!("changes            {:>10} per second", thousands(changes));
    println!("as whole documents {:>10} GB per second", thousands(changes * DOC / 1_000_000_000));
    println!("as small changes   {:>10} MB per second, {} times less", thousands(changes * CHANGE / 1_000_000), thousands(DOC / CHANGE));
    println!("document servers   {:>10} if one takes care of 20,000 open documents", thousands(OPEN_DOCS / 20_000));
    let day = changes / 5 * CHANGE * 86_400;
    println!("history            {:>10.1} TB per day, with an average of a fifth of the busy hour", day as f64 / 1e12);
}
