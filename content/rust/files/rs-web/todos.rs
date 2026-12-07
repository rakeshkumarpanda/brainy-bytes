// 4.3 Web servers with axum
// Example "todos" from the lesson. It needs these crates in Cargo.toml: axum = "0.8", tokio = { version = "1", features = ["full"] }, tower = { version = "0.5", features = ["util"] }, http-body-util = "0.1", serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::{Arc, Mutex};
use axum::{body::Body, extract::{Path, State}, http::{Request, StatusCode}, routing::get, Json, Router};
use http_body_util::BodyExt;
use serde::{Deserialize, Serialize};
use tower::ServiceExt;

#[derive(Serialize, Clone)]
struct Todo { id: u32, title: String, done: bool }

#[derive(Deserialize)]
struct NewTodo { title: String }

type Db = Arc<Mutex<Vec<Todo>>>;                  // shared by every request

async fn list(State(db): State<Db>) -> Json<Vec<Todo>> {
    Json(db.lock().unwrap().clone())
}

async fn create(State(db): State<Db>, Json(new): Json<NewTodo>) -> (StatusCode, Json<Todo>) {
    let mut todos = db.lock().unwrap();
    let todo = Todo { id: todos.len() as u32 + 1, title: new.title, done: false };
    todos.push(todo.clone());
    (StatusCode::CREATED, Json(todo))
}

async fn one(State(db): State<Db>, Path(id): Path<u32>) -> Result<Json<Todo>, (StatusCode, String)> {
    db.lock().unwrap().iter().find(|t| t.id == id).cloned().map(Json)
        .ok_or((StatusCode::NOT_FOUND, format!("no todo with id {id}")))
}

fn app() -> Router {
    let db: Db = Arc::new(Mutex::new(Vec::new()));
    Router::new()
        .route("/todos", get(list).post(create))
        .route("/todos/{id}", get(one))
        .with_state(db)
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
    send(&app, "POST", "/todos", r#"{"title": "learn axum"}"#).await;
    send(&app, "POST", "/todos", r#"{"title": "drink water"}"#).await;
    send(&app, "GET", "/todos", "").await;
    send(&app, "GET", "/todos/2", "").await;
    send(&app, "GET", "/todos/9", "").await;
    send(&app, "GET", "/todos/abc", "").await;
    send(&app, "POST", "/todos", r#"{"name": "oops"}"#).await;
    send(&app, "POST", "/todos", r#"{"title": "#).await;
}
