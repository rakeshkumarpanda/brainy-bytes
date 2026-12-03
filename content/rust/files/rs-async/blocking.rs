// 3.4 Async and await with Tokio
// Example "blocking" from the lesson. It needs these crates in Cargo.toml: tokio = { version = "1", features = ["full"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::Duration;

fn heavy_sum(n: u64) -> u64 {
    std::thread::sleep(Duration::from_millis(100));   // pretend this is slow CPU work
    (1..=n).sum()
}

#[tokio::main]
async fn main() {
    let result = tokio::task::spawn_blocking(|| heavy_sum(1000)).await.unwrap();
    println!("sum computed on a blocking thread: {result}");
    let words = tokio::spawn(async { "the async threads stayed free meanwhile" }).await.unwrap();
    println!("{words}");
}
