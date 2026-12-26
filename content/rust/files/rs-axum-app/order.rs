// A.1 A production Axum app: extractors, state, errors and layers
// Example "order" from the lesson. It does NOT compile on purpose: read the error, then fix it. It needs these crates in Cargo.toml: axum = { version = "0.8.9", features = ["macros"] }, tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use axum::{debug_handler, extract::State, routing::post, Json, Router};
use serde::Deserialize;

#[derive(Clone)]
struct AppState;

#[derive(Deserialize)]
struct NewOrder {
    dish: String,
}

#[debug_handler]          // better compiler messages for this handler (axum "macros" feature)
async fn order(Json(new): Json<NewOrder>, State(_st): State<AppState>) -> String {
    format!("one {}", new.dish)
}

#[tokio::main]
async fn main() {
    let app = Router::new().route("/orders", post(order)).with_state(AppState);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
