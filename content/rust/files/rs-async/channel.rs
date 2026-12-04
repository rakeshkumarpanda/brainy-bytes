// 3.4 Async and await with Tokio
// Example "channel" from the lesson. It needs these crates in Cargo.toml: tokio = { version = "1", features = ["full"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::Duration;
use tokio::sync::mpsc;

#[tokio::main]
async fn main() {
    let (tx, mut rx) = mpsc::channel(8);          // bounded, like sync_channel
    for id in 1..=2 {
        let tx = tx.clone();
        tokio::spawn(async move {
            for n in 1..=2 {
                tokio::time::sleep(Duration::from_millis(50 * id)).await;
                tx.send(format!("sensor {id} reading {n}")).await.unwrap();
            }
        });
    }
    drop(tx);
    while let Some(msg) = rx.recv().await {
        println!("{msg}");
    }
    println!("all sensors stopped");
}
