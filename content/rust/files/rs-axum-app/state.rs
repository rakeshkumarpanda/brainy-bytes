// A.1 A production Axum app: extractors, state, errors and layers
// Example "state" from the lesson. It needs these crates in Cargo.toml: axum = { version = "0.8.9", features = ["macros"] }, tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1"
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::sync::{
    atomic::{AtomicU64, Ordering},
    Arc,
};

use axum::{
    extract::{FromRef, State},
    routing::get,
    Router,
};

// read once at start up, then shared read only by every request
struct Config {
    shop_name: String,
    max_page: u32,
}

#[derive(Clone)]                       // cloned for every request, so keep it cheap: only Arcs inside
struct AppState {
    config: Arc<Config>,
    visits: Arc<AtomicU64>,
}

// lets a handler ask for just the part it needs: State<Arc<Config>>
impl FromRef<AppState> for Arc<Config> {
    fn from_ref(s: &AppState) -> Self {
        s.config.clone()
    }
}

async fn home(State(st): State<AppState>) -> String {
    let n = st.visits.fetch_add(1, Ordering::Relaxed) + 1;   // no lock needed for a counter
    format!("welcome to {}, you are visitor {n}\n", st.config.shop_name)
}

async fn limits(State(cfg): State<Arc<Config>>) -> String {
    format!("pages hold at most {} dishes\n", cfg.max_page)
}

fn config_from_env() -> Result<Config, String> {
    let shop_name = std::env::var("SHOP_NAME").map_err(|_| "SHOP_NAME is not set".to_string())?;
    let max_page = std::env::var("MAX_PAGE").unwrap_or_else(|_| "50".into())
        .parse().map_err(|e| format!("MAX_PAGE: {e}"))?;
    Ok(Config { shop_name, max_page })
}

#[tokio::main]
async fn main() {
    let config = match config_from_env() {
        Ok(c) => c,
        Err(e) => {
            eprintln!("bad config: {e}");      // fail at start up, not on the first request
            std::process::exit(1);
        }
    };
    let state = AppState { config: Arc::new(config), visits: Arc::new(AtomicU64::new(0)) };
    let app = Router::new().route("/", get(home)).route("/limits", get(limits)).with_state(state);
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
    println!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
