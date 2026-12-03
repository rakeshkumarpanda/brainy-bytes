// 3.4 Async and await with Tokio
// Example "many" from the lesson. It needs these crates in Cargo.toml: tokio = { version = "1", features = ["full"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::{Duration, Instant};
use tokio::time::sleep;

#[tokio::main]
async fn main() {
    let start = Instant::now();
    let mut handles = Vec::new();
    for i in 0..10_000 {
        handles.push(tokio::spawn(async move {
            sleep(Duration::from_millis(500)).await;
            i
        }));
    }
    let mut sum: u64 = 0;
    for h in handles {
        sum += h.await.unwrap();
    }
    println!("10000 tasks each waited 500 ms, sum of ids {sum}");
    println!("total time under one second: {}", start.elapsed() < Duration::from_secs(1));
}
