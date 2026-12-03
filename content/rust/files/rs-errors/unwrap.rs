// 1.6 Error handling: panic and Result
// Example "unwrap" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let port: u16 = "8080".parse().unwrap();           // fine: it is Ok
    println!("port {port}");
    let level: u8 = "9".parse().expect("level must be a number 0 to 255");
    println!("level {level}");
    let retries: u8 = "lots".parse().unwrap_or(3);     // a default instead of a panic
    println!("retries {retries}");
    let broken: u8 = "300".parse().expect("level must be a number 0 to 255");
    println!("never printed {broken}");
}
