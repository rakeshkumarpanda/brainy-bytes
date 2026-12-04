// 3.4 Async and await with Tokio
// Example "select" from the lesson. It needs these crates in Cargo.toml: tokio = { version = "1", features = ["full"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::Duration;
use tokio::time::{sleep, timeout};

async fn slow_server() -> &'static str {
    sleep(Duration::from_millis(500)).await;
    "server reply"
}

#[tokio::main]
async fn main() {
    match timeout(Duration::from_millis(200), slow_server()).await {
        Ok(v) => println!("got {v}"),
        Err(_) => println!("gave up after 200 ms"),
    }
    tokio::select! {
        v = slow_server() => println!("server first: {v}"),
        _ = sleep(Duration::from_millis(100)) => println!("timer first, the server future is dropped"),
    }
}
