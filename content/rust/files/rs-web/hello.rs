// 4.3 Web servers with axum
// Example "hello" from the lesson. It needs these crates in Cargo.toml: axum = "0.8", tokio = { version = "1", features = ["full"] }, tower = { version = "0.5", features = ["util"] }, http-body-util = "0.1", serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use axum::{body::Body, extract::Path, http::Request, routing::get, Router};
use http_body_util::BodyExt;
use tower::ServiceExt;

async fn home() -> &'static str {
    "Welcome to the brainy shop"
}

async fn hello(Path(name): Path<String>) -> String {   // {name} from the URL
    format!("Hello, {name}!")
}

fn app() -> Router {
    Router::new()
        .route("/", get(home))
        .route("/hello/{name}", get(hello))
}

// a helper that sends one request to the app without any network, the way axum's own tests do
async fn send(app: &Router, method: &str, uri: &str, body: &str) {
    let req = Request::builder()
        .method(method)
        .uri(uri)
        .header("content-type", "application/json")
        .body(Body::from(body.to_string()))
        .unwrap();
    let res = app.clone().oneshot(req).await.unwrap();
    let status = res.status();
    let bytes = res.into_body().collect().await.unwrap().to_bytes();
    println!("{method} {uri} -> {status} {}", String::from_utf8_lossy(&bytes));
}

#[tokio::main]
async fn main() {
    let app = app();
    send(&app, "GET", "/", "").await;
    send(&app, "GET", "/hello/Asha", "").await;
    send(&app, "GET", "/nothing-here", "").await;
    send(&app, "POST", "/", "").await;
}
