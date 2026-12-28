// A.1 A production Axum app: extractors, state, errors and layers
// Example "wrongorder" from the lesson. It does NOT compile on purpose: read the error, then fix it. It needs these crates in Cargo.toml: axum = { version = "0.8.9", features = ["macros"] }, tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1", tower = "0.5.3", tower-http = { version = "0.7.1", features = ["trace", "cors", "timeout", "request-id"] }, tracing = "0.1.45", tracing-subscriber = "0.3.24"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::Duration;

use axum::{http::StatusCode, routing::get, Router};
use tower::ServiceBuilder;
use tower_http::{timeout::TimeoutLayer, trace::TraceLayer};

#[tokio::main]
async fn main() {
    let layers = ServiceBuilder::new()
        .layer(TimeoutLayer::with_status_code(StatusCode::REQUEST_TIMEOUT, Duration::from_secs(1)))
        .layer(TraceLayer::new_for_http());      // Trace inside Timeout
    let app: Router = Router::new().route("/", get(|| async { "hi" })).layer(layers);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
