// A.1 A production Axum app: extractors, state, errors and layers
// Example "errors" from the lesson. It needs these crates in Cargo.toml: axum = { version = "0.8.9", features = ["macros"] }, tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1", tracing = "0.1.45", tracing-subscriber = "0.3.24"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::{collections::HashMap, sync::{Arc, RwLock}};

use axum::{
    extract::{rejection::JsonRejection, DefaultBodyLimit, FromRequest, Path, State},
    http::StatusCode,
    response::{IntoResponse, Response},
    routing::{get, post},
    Json, Router,
};
use serde::{Deserialize, Serialize};
use serde_json::json;

// one error type for the whole app
enum AppError {
    NotFound(String),
    BadInput(String),
    Rejected(StatusCode, String),
    OutOfStock { dish: String, left: u32 },
    Internal(String),
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let (status, code, message) = match self {
            AppError::NotFound(m) => (StatusCode::NOT_FOUND, "not_found", m),
            AppError::BadInput(m) => (StatusCode::UNPROCESSABLE_ENTITY, "bad_input", m),
            AppError::Rejected(status, m) => (status, "bad_request", m),
            AppError::OutOfStock { dish, left } => (StatusCode::CONFLICT, "out_of_stock", format!("only {left} {dish} left")),
            AppError::Internal(m) => {
                tracing::error!("internal error: {m}");      // the details go to the log
                (StatusCode::INTERNAL_SERVER_ERROR, "internal", "something went wrong".to_string())
            }
        };
        (status, Json(json!({ "error": code, "message": message }))).into_response()
    }
}

// turn axum's own JSON rejection into our error, so every error has the same shape
impl From<JsonRejection> for AppError {
    fn from(r: JsonRejection) -> Self {
        AppError::Rejected(r.status(), r.body_text())   // keeps 400, 413, 415 or 422
    }
}

// a Json extractor that rejects with AppError instead of plain text
#[derive(FromRequest)]
#[from_request(via(Json), rejection(AppError))]
struct AppJson<T>(T);

#[derive(Clone, Default)]
struct AppState {
    stock: Arc<RwLock<HashMap<String, u32>>>,
}

#[derive(Deserialize)]
struct Order {
    dish: String,
    qty: u32,
}

#[derive(Serialize)]
struct Receipt {
    dish: String,
    qty: u32,
    left: u32,
}

async fn stock(State(st): State<AppState>, Path(dish): Path<String>) -> Result<Json<u32>, AppError> {
    let s = st.stock.read().map_err(|e| AppError::Internal(e.to_string()))?;
    s.get(&dish).copied().map(Json).ok_or(AppError::NotFound(format!("no dish called {dish}")))
}

async fn order(State(st): State<AppState>, AppJson(o): AppJson<Order>) -> Result<(StatusCode, Json<Receipt>), AppError> {
    if o.qty == 0 {
        return Err(AppError::BadInput("qty must be at least 1".into()));
    }
    let mut s = st.stock.write().map_err(|e| AppError::Internal(e.to_string()))?;
    let left = s.get_mut(&o.dish).ok_or_else(|| AppError::NotFound(format!("no dish called {}", o.dish)))?;
    if *left < o.qty {
        return Err(AppError::OutOfStock { dish: o.dish, left: *left });
    }
    *left -= o.qty;
    Ok((StatusCode::CREATED, Json(Receipt { dish: o.dish, qty: o.qty, left: *left })))
}

async fn boom() -> Result<String, AppError> {
    let n: u32 = "not a number".parse().map_err(|e: std::num::ParseIntError| AppError::Internal(e.to_string()))?;
    Ok(n.to_string())
}

async fn not_found() -> AppError {
    AppError::NotFound("no such page".into())
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt().without_time().with_target(false).init();
    let state = AppState::default();
    state.stock.write().unwrap().extend([("dosa".to_string(), 3), ("idli".to_string(), 10)]);
    let app = Router::new()
        .route("/stock/{dish}", get(stock))
        .route("/orders", post(order))
        .route("/boom", get(boom))
        .fallback(not_found)
        .layer(DefaultBodyLimit::max(1024))       // 1 KiB is plenty for an order
        .with_state(state);
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
    tracing::info!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
