// 3.4 Async and await with Tokio
// Example "spawn" from the lesson. It needs these crates in Cargo.toml: tokio = { version = "1", features = ["full"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::Duration;
use tokio::time::sleep;

#[tokio::main]
async fn main() {
    let mut handles = Vec::new();
    for id in 1..=3 {
        handles.push(tokio::spawn(async move {   // a task: very cheap, not an OS thread
            sleep(Duration::from_millis(100 * (4 - id))).await;
            println!("task {id} finished");
            id * 10
        }));
    }
    let mut total = 0;
    for h in handles {
        total += h.await.unwrap();                // JoinHandle is a future too
    }
    println!("total of results: {total}");
}
