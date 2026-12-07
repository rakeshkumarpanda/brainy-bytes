// 4.3 Web servers with axum
// Example "server" from the lesson. It needs these crates in Cargo.toml: axum = "0.8", tokio = { version = "1", features = ["full"] }, tower = { version = "0.5", features = ["util"] }, http-body-util = "0.1", serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use axum::{routing::get, Router};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};

#[tokio::main]
async fn main() {
    let app = Router::new().route("/", get(|| async { "Hello from a real socket" }));
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();   // port 0: any free port
    let addr = listener.local_addr().unwrap();
    println!("listening on 127.0.0.1 (a free port was picked)");
    tokio::spawn(async move { axum::serve(listener, app).await.unwrap() });

    // a tiny client: write a raw HTTP request and read the answer
    let mut stream = TcpStream::connect(addr).await.unwrap();
    stream.write_all(b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n").await.unwrap();
    let mut reply = String::new();
    stream.read_to_string(&mut reply).await.unwrap();
    println!("status line: {}", reply.lines().next().unwrap());
    println!("body: {}", reply.split("\r\n\r\n").nth(1).unwrap());
}
