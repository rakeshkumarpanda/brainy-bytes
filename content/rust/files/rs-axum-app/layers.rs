// A.1 A production Axum app: extractors, state, errors and layers
// Example "layers" from the lesson. It needs these crates in Cargo.toml: axum = { version = "0.8.9", features = ["macros"] }, tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1", tower = "0.5.3", tower-http = { version = "0.7.1", features = ["trace", "cors", "timeout", "request-id"] }, tracing = "0.1.45", tracing-subscriber = "0.3.24"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::time::Duration;

use axum::{
    extract::Request,
    http::{HeaderName, HeaderValue, Method, StatusCode},
    middleware::{self, Next},
    response::Response,
    routing::get,
    Router,
};
use tower::ServiceBuilder;
use tower_http::{
    cors::CorsLayer,
    request_id::{MakeRequestUuid, PropagateRequestIdLayer, SetRequestIdLayer},
    timeout::TimeoutLayer,
    trace::{DefaultOnResponse, TraceLayer},
};
use tracing::{info, Level};

// our own small middleware: it runs before and after everything inside it
async fn stamp(req: Request, next: Next) -> Response {
    info!("stamp: before the handler");
    let res = next.run(req).await;
    info!("stamp: after the handler, status {}", res.status());
    res
}

async fn hello() -> &'static str {
    info!("handler: cooking");
    "hello\n"
}

async fn slow() -> &'static str {
    tokio::time::sleep(Duration::from_secs(3)).await;   // a stuck database call, for example
    "too late\n"
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt().without_time().with_target(false).init();
    let x_request_id = HeaderName::from_static("x-request-id");

    // the first layer listed is the outermost one: it sees the request first and the response last
    let layers = ServiceBuilder::new()
        .layer(SetRequestIdLayer::new(x_request_id.clone(), MakeRequestUuid))
        .layer(TraceLayer::new_for_http()
            .make_span_with(|req: &Request| {
                let id = req.headers().get("x-request-id").and_then(|v| v.to_str().ok()).unwrap_or("-");
                tracing::info_span!("req", id, method = %req.method(), uri = %req.uri())
            })
            .on_response(DefaultOnResponse::new().level(Level::INFO)))
        .layer(PropagateRequestIdLayer::new(x_request_id))
        .layer(TimeoutLayer::with_status_code(StatusCode::REQUEST_TIMEOUT, Duration::from_secs(1)))
        .layer(CorsLayer::new()
            .allow_origin(HeaderValue::from_static("https://shop.example"))
            .allow_methods([Method::GET, Method::POST]))
        .layer(middleware::from_fn(stamp));

    let app = Router::new()
        .route("/hello", get(hello))
        .route("/slow", get(slow))
        .layer(layers);
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
    info!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
