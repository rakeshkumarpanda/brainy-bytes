// 3.4 Async and await with Tokio
// Example "first" from the lesson. It needs these crates in Cargo.toml: tokio = { version = "1", features = ["full"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::{Duration, Instant};
use tokio::time::sleep;

async fn fetch(name: &str, ms: u64) -> String {
    sleep(Duration::from_millis(ms)).await;    // waiting here frees the thread for others
    format!("{name} done after {ms} ms")
}

#[tokio::main]
async fn main() {
    let start = Instant::now();
    let a = fetch("weather", 300).await;
    let b = fetch("news", 200).await;
    println!("{a}\n{b}");
    println!("one after another took about {} ms", start.elapsed().as_millis() / 100 * 100);

    let start = Instant::now();
    let (a, b) = tokio::join!(fetch("weather", 300), fetch("news", 200));
    println!("{a}\n{b}");
    println!("together took about {} ms", start.elapsed().as_millis() / 100 * 100);
}
