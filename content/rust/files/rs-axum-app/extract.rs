// A.1 A production Axum app: extractors, state, errors and layers
// Example "extract" from the lesson. It needs these crates in Cargo.toml: axum = { version = "0.8.9", features = ["macros"] }, tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::collections::HashMap;

use axum::{
    extract::{Path, Query, State},
    http::{HeaderMap, Method, Uri},
    routing::{get, post},
    Json, Router,
};
use serde::Deserialize;
use serde_json::{json, Value};

#[derive(Clone)]
struct AppState {
    shop: &'static str,
}

#[derive(Deserialize)]
struct Paging {
    page: Option<u32>,
    per_page: Option<u32>,
}

#[derive(Deserialize)]
struct NewOrder {
    dish: String,
    qty: u32,
}

// parts of the request first (method, uri, headers, path, query, state), the body last
async fn order(
    method: Method,
    uri: Uri,
    headers: HeaderMap,
    Path(table): Path<u32>,
    Query(q): Query<HashMap<String, String>>,
    State(st): State<AppState>,
    Json(new): Json<NewOrder>,
) -> Json<Value> {
    let agent = headers.get("user-agent").and_then(|v| v.to_str().ok()).unwrap_or("none");
    Json(json!({
        "shop": st.shop, "method": method.as_str(), "uri": uri.to_string(), "agent": agent,
        "table": table, "rush": q.get("rush").map(|s| s.as_str()) == Some("yes"),
        "dish": new.dish, "qty": new.qty,
    }))
}

async fn menu(Query(p): Query<Paging>) -> String {
    let page = p.page.unwrap_or(1);
    let per = p.per_page.unwrap_or(10).min(50);          // never trust a size the client picks
    format!("menu page {page}, {per} dishes per page\n")
}

#[tokio::main]
async fn main() {
    let state = AppState { shop: "brainy diner" };
    let app = Router::new()
        .route("/menu", get(menu))
        .route("/tables/{table}/orders", post(order))
        .with_state(state);
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
    println!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
