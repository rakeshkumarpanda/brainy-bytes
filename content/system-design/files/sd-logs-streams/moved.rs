// 5.1 Logs, Kafka and brokers
// Program "moved" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 moved.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How many keys move to another partition when the number of partitions changes?
fn crc32(text: &str) -> u32 {
    let mut crc = u32::MAX;
    for byte in text.bytes() {
        crc ^= byte as u32;
        for _ in 0..8 {
            crc = (crc >> 1) ^ if crc & 1 == 1 { 0xedb8_8320 } else { 0 };
        }
    }
    !crc
}

fn moved(keys: &[String], old: u32, new: u32) -> usize {
    keys.iter().map(|k| crc32(k)).filter(|h| h % old != h % new).count()
}

fn main() {
    let keys: Vec<String> = (0..12_000).map(|n| format!("order-{n}")).collect();
    for (old, new) in [(6, 7), (6, 8), (6, 12)] {
        let share = 100.0 * moved(&keys, old, new) as f64 / keys.len() as f64;
        println!("from {old} to {new:2} partitions: {share:.0}% of the keys move");
    }
}
