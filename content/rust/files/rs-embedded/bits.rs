// 5.3 no_std and embedded Rust
// Example "bits" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn show(name: &str, v: u8) {
    println!("{name:<16} {v:08b}  ({v})");
}

fn main() {
    let mut port: u8 = 0b0000_0000;
    show("start", port);
    port |= 1 << 5;                  // set bit 5: LED on
    show("set bit 5", port);
    port |= (1 << 0) | (1 << 2);     // set bits 0 and 2
    show("set bits 0, 2", port);
    port &= !(1 << 2);               // clear bit 2
    show("clear bit 2", port);
    port ^= 1 << 5;                  // toggle bit 5: LED off
    show("toggle bit 5", port);
    println!("is bit 0 set: {}", port & (1 << 0) != 0);
}
