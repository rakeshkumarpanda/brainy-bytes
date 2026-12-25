# Axum in production A.1: a production shaped Axum app. Follows the axum 0.8.9 docs and source (extract module: the
# order of extractors, FromRequestParts for every argument but the last, FromRequest for the body, rejections with
# their status codes, #[debug_handler] from the macros feature, State with FromRef, the FromRequest derive with
# via and rejection, DefaultBodyLimit, Router::fallback, middleware::from_fn), tower 0.5.3 ServiceBuilder, and
# tower-http 0.7.1 (TraceLayer with DefaultMakeSpan and DefaultOnResponse, TimeoutLayer::with_status_code because
# TimeoutLayer::new is deprecated since 0.6.7, CorsLayer, SetRequestIdLayer with MakeRequestUuid and
# PropagateRequestIdLayer). Stories: Discord, Why Discord is switching from Go to Rust (4 Feb 2020, Read States
# service, latency spikes about every 2 minutes from Go garbage collection, gone in Rust), and the Google SRE book
# chapter Addressing Cascading Failures (set a deadline, propagate it, no deadline lets old work hold resources).
# Every program is a real Cargo project compiled with rustc 1.100.1, started as a server and sent real requests at
# build time by axumkit.py. The outputs are those real runs.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, files, talk, compiler, show, term, setup, lab, stack, local, see, ossteps
from axumkit import req

chapter('rs-axum-app')
K = RKit()
AX = {'axum': '{ version = "0.8.9", features = ["macros"] }', 'tokio': '{ version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }',
      'serde': '{ version = "1", features = ["derive"] }', 'serde_json': '1'}
LAY = dict(AX, **{'tower': '0.5.3', 'tower-http': '{ version = "0.7.1", features = ["trace", "cors", "timeout", "request-id"] }',
                  'tracing': '0.1.45', 'tracing-subscriber': '0.3.24'})
SERVE = r'''
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();'''

K.code('extract', r'''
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
        .with_state(state);''' + SERVE + r'''
    println!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
''', deps=AX, app={'requests': [
    req('GET', '/menu'),
    req('GET', '/menu?page=2&per_page=500'),
    req('POST', '/tables/7/orders?rush=yes', json_body={'dish': 'dosa', 'qty': 2}, headers={'user-agent': 'curl/8.11'}),
    req('POST', '/tables/seven/orders', json_body={'dish': 'dosa', 'qty': 2}),
    req('POST', '/tables/7/orders', json_body={'dish': 'dosa'}),
    req('POST', '/tables/7/orders', body='{"dish": "dosa", "qty": 2}', note='no content-type header this time'),
    req('GET', '/menu?page=two'),
]})

K.code('order', r'''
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
''', deps=AX, fail=True, app={'run': False})

K.code('state', r'''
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
    let app = Router::new().route("/", get(home)).route("/limits", get(limits)).with_state(state);''' + SERVE + r'''
    println!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
''', deps=AX, app={'env': {'SHOP_NAME': 'Brainy Diner', 'MAX_PAGE': '25'}, 'requests': [
    req('GET', '/'), req('GET', '/'), req('GET', '/limits'),
]})

K.code('errors', r'''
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
        .with_state(state);''' + SERVE + r'''
    tracing::info!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
''', deps=dict(AX, tracing='0.1.45', **{'tracing-subscriber': '0.3.24'}), app={'requests': [
    req('GET', '/stock/dosa'),
    req('POST', '/orders', json_body={'dish': 'dosa', 'qty': 2}),
    req('POST', '/orders', json_body={'dish': 'dosa', 'qty': 5}),
    req('POST', '/orders', json_body={'dish': 'pizza', 'qty': 1}),
    req('POST', '/orders', json_body={'dish': 'dosa'}),
    req('POST', '/orders', json_body={'dish': 'x' * 2000, 'qty': 1}, note='big.json is an order with a dish name of 2000 letters'),
    req('POST', '/orders', body='{"dish": "dosa", "qty": 1}', note='no content-type header'),
    req('GET', '/boom'),
    req('GET', '/nope'),
]})

K.code('layers', r'''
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
        .layer(layers);''' + SERVE + r'''
    info!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
''', deps=LAY, app={'wait': 0.3, 'requests': [
    req('GET', '/hello', headers={'x-request-id': 'order-42'}),
    req('GET', '/slow', show_headers=['x-request-id', 'content-length']),
    req('OPTIONS', '/hello', headers={'origin': 'https://shop.example', 'access-control-request-method': 'POST'}, note='what a browser sends first before a cross site POST (a preflight)'),
    req('GET', '/hello', headers={'origin': 'https://evil.example'}, note='a page on another site asks'),
]})

K.code('wrongorder', r'''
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
''', deps=LAY, fail=True, app={'run': False})

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'From a demo to a service', f'''
{talk('Think of a busy restaurant kitchen. A waiter brings an order ticket, a cook reads the table number, the dishes and any notes, cooks, and sends the plate back out. A real kitchen also has rules around the cooking: every ticket gets a number, a manager notes how long each plate took, an order that takes too long is cancelled politely, and only waiters from this restaurant may hand in tickets. An Axum service works the same way. The web chapter taught you to take orders. This part teaches you to run the whole kitchen, the way companies run Rust services in production.')}
{wwh('<p>A production service is a web app that strangers depend on. It reads every request carefully, answers errors in one clear shape, never waits for ever, writes a log line you can search, and keeps data and passwords safe.</p>',
     '<p>A demo works when everything goes right. Production is mostly what happens when things go wrong: a wrong body, a slow database, a browser from another site, a crash in the middle of a change.</p>',
     '<p>Axum gives you three tools for that. Extractors read the request and reject bad input. Your own error type turns every failure into a clear response. Tower layers wrap the app with timeouts, CORS and tracing.</p>')}
{scene('Discord moves a hot service to Rust', '<p>On 4 February 2020 Discord wrote <a href="https://discord.com/blog/why-discord-is-switching-from-go-to-rust" target="_blank" rel="noopener">Why Discord is switching from Go to Rust</a>. Their Read States service remembers which messages every user has read, and it runs on every connect, every message sent and every message read. The Go version had latency spikes about every two minutes, which they traced to garbage collection. The Rust version, on Tokio, had no such spikes and, after tuning, beat the Go version on latency, CPU and memory. That is the kind of service this part builds: small, busy and steady.</p>')}
{see('rust', 'rs-web', 'Start with the web chapter', 'Routes, handlers, Path, Query, Json, State and status codes are taught there. This chapter builds on it and does not repeat it.')}
{see('rust', 'rs-async', 'Async and Tokio', 'Every handler is an async function running on Tokio. Read that chapter if await and tasks are new.')}
{ossteps('Install Rust and curl',
    '<ol><li>Open Terminal and run <code>curl --proto \'=https\' --tlsv1.2 -sSf https://sh.rustup.rs | sh</code>.</li><li>Open a new terminal and check <code>rustc --version</code> (1.100 or newer) and <code>cargo --version</code>.</li><li>curl is already installed on macOS. Check with <code>curl --version</code>.</li></ol>',
    '<ol><li>Download and run <code>rustup-init.exe</code> from rustup.rs. Accept the Visual Studio C++ build tools it asks for.</li><li>Open a new PowerShell and check <code>rustc --version</code> and <code>cargo --version</code>.</li><li>Windows 10 and 11 ship <code>curl.exe</code>. In PowerShell type <code>curl.exe</code>, because plain curl is an alias for another command.</li></ol>',
    '<ol><li>Run <code>curl --proto \'=https\' --tlsv1.2 -sSf https://sh.rustup.rs | sh</code>, then <code>source ~/.cargo/env</code>.</li><li>Install a C linker if you have none: <code>sudo apt install build-essential</code> on Ubuntu or Debian, <code>sudo dnf install gcc</code> on Fedora.</li><li>Check <code>rustc --version</code>, <code>cargo --version</code> and <code>curl --version</code>.</li></ol>',
    '<ol><li>Turn on the Linux development environment in Settings, then follow the Linux steps in its terminal.</li></ol>')}
{show('Cargo.toml for this chapter', '[package]\nname = "diner"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]\naxum = { version = "0.8.9", features = ["macros"] }\ntokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }\nserde = { version = "1", features = ["derive"] }\nserde_json = "1"\ntower = "0.5.3"\ntower-http = { version = "0.7.1", features = ["trace", "cors", "timeout", "request-id"] }\ntracing = "0.1.45"\ntracing-subscriber = "0.3.24"',
      {7: 'macros adds #[debug_handler] and the FromRequest derive. Everything else in axum is on by default.', 8: 'Only the Tokio parts a server needs. features = ["full"] also works but compiles more.', 12: 'tower-http has one feature per middleware, so you only compile what you use.', 13: 'tracing writes structured log lines, tracing-subscriber prints them.'}, 'toml')}
{stack([
    ['axum 0.8.9', 'Router, extractors, responses', 'The web layer'],
    ['tokio 1.55', 'The async runtime and the TCP listener', 'Always with axum'],
    ['tower 0.5 and tower-http 0.7', 'Middleware: timeouts, CORS, tracing, request ids, body limits', 'Every production app'],
    ['tracing', 'Structured logs with spans per request', 'Every production app'],
    ['sqlx 0.9', 'Async Postgres with checked queries', 'Next chapter'],
    ['argon2 and jsonwebtoken', 'Password hashing and tokens', 'The auth chapter'],
])}
''', kw=['production', 'service', 'Axum', 'Discord', 'Read States', 'Cargo.toml', 'tower-http', 'setup'])

K.lesson('extract', 'Extractors read the request in order', f'''
{talk('An extractor is a type you put in the handler arguments, and axum fills it from the request before your code runs. Method, Path, Query and HeaderMap read the head of the request. State hands over shared data. Json reads the body. The head can be read many times, but the body is a stream that can be read only once. That is why axum has two traits: FromRequestParts for everything that only looks at the head, and FromRequest for the one extractor that eats the body. The body extractor must be the last argument. If any extractor fails, axum answers with its rejection, like 400 or 422, and your handler never runs.')}
{local('extract', 'It starts a real server on port 3000 and waits for requests. Send the same curl commands from a second terminal, then press Ctrl+C.')}
{viz('rsextract')}
{table(['Extractor', 'Reads', 'Trait', 'When it says no'], [
    ['<code>Method</code>, <code>Uri</code>, <code>HeaderMap</code>', 'the request head', 'FromRequestParts', 'never'],
    ['<code>Path&lt;T&gt;</code>', 'parts of the URL like {{table}}', 'FromRequestParts', '400 if a part does not parse'],
    ['<code>Query&lt;T&gt;</code>', 'the text after ?', 'FromRequestParts', '400 if it does not fit T'],
    ['<code>State&lt;S&gt;</code>', 'the shared state, not the request', 'FromRequestParts', 'never at run time, wrong types do not compile'],
    ['<code>Json&lt;T&gt;</code>', 'the body', 'FromRequest', '415 wrong content type, 400 not JSON, 422 wrong shape, 413 too big'],
    ['<code>String</code>, <code>Bytes</code>', 'the body as text or bytes', 'FromRequest', '400 if the text is not UTF-8, 413 too big'],
])}
<p>Put the body extractor first and the program does not compile. With <code>#[debug_handler]</code> the compiler tells you exactly why:</p>
{local('order', 'It is meant to fail. Fix it by moving Json to the end, after State.')}
{compiler('Two errors, one cause. The first one comes from #[debug_handler] and says it plainly: Json consumes the request body and must be the last argument. The second is what you get without the macro, the trait Handler is not implemented, and its note even suggests the macro. Whenever a handler gives that long Handler error, add #[debug_handler] for a moment.')}
{note('Never trust a number the client picks. The menu handler caps per_page at 50, so asking for 500 does not make the server send ten times more rows.', 'warn')}
''', kw=['extractor', 'FromRequestParts', 'FromRequest', 'Path', 'Query', 'HeaderMap', 'Json', 'rejection', 'debug_handler', '415', '422', 'body last'])

K.lesson('state', 'Shared state and configuration', f'''
{talk('Every request needs some things that live longer than the request: settings, a database pool, a counter. You put them in one AppState struct and give it to the router with with_state. axum clones the state for each request, so keep only cheap things inside, usually Arc pointers. Read the settings from environment variables once at start up, and stop with a clear message if one is missing, so a bad deploy fails at once instead of on the first customer. FromRef lets a handler ask for just one piece of the state.')}
{local('state', 'It reads SHOP_NAME and MAX_PAGE from the environment. Run it with SHOP_NAME="Brainy Diner" cargo run.')}
{steps('What the state example did', [
    'At start up it read SHOP_NAME and MAX_PAGE. Without SHOP_NAME it would print bad config and exit with code 1.',
    'The counter is an <code>AtomicU64</code> in an Arc. fetch_add changes it safely from many requests at once with no lock.',
    'The visitor number went 1, then 2, because both requests shared the same Arc.',
    '<code>/limits</code> asked for <code>State&lt;Arc&lt;Config&gt;&gt;</code>. The FromRef impl took it out of AppState.'])}
{table(['Kind of data', 'Put it in state as', 'Why'], [
    ['Settings read once', '<code>Arc&lt;Config&gt;</code>', 'shared, never changes, cheap to clone'],
    ['A database pool', '<code>PgPool</code>', 'it is already an Arc inside'],
    ['A counter', '<code>Arc&lt;AtomicU64&gt;</code>', 'no lock needed'],
    ['A small map that changes', '<code>Arc&lt;RwLock&lt;HashMap&gt;&gt;</code>', 'many readers or one writer'],
    ['Anything per request', 'not state, an extractor', 'state is shared by everyone'],
])}
{note('A std Mutex or RwLock guard must never be held across an .await. Lock, copy what you need, drop the guard, then await. If you truly must hold a lock while awaiting, use tokio::sync::Mutex.', 'warn')}
{deep('State or Extension', '<p>axum also has <code>Extension&lt;T&gt;</code>, which puts a value into the request extensions with a layer. It is checked at run time: forget the layer and every request gets 500. <code>State</code> is checked by the compiler, so prefer it. Extensions are still the right tool for values that a middleware makes per request, such as the logged in user, which the auth chapter shows.</p>')}
''', kw=['State', 'AppState', 'with_state', 'FromRef', 'Arc', 'AtomicU64', 'config', 'environment variables', 'Extension'])

K.lesson('errors', 'Errors that answer politely', f'''
{talk('A handler can return anything that implements IntoResponse. So give your app one error enum, implement IntoResponse for it once, and return Result with that error from every handler. The question mark operator then works everywhere. Each variant picks a status code and a short message in one JSON shape that clients can rely on. Internal errors are special: write the details to your log and send the client only something went wrong, because stack traces and database messages help attackers more than users. axum’s own rejections, like a bad JSON body, can be turned into the same shape too.')}
{local('errors', 'Start it, then try the curl commands. The 500 answer shows how the details stay in the server log.')}
{steps('Read the answers', [
    'Every error, from ours to axum’s, came back as JSON with an error code and a message.',
    'Asking for 5 dosas when 1 is left gave 409 Conflict. The request was fine, the state of the world said no.',
    'A missing qty kept axum’s 422, and a missing content type kept 415. The From impl reuses <code>JsonRejection::status()</code>.',
    'The 2000 letter order hit <code>DefaultBodyLimit::max(1024)</code> and got 413 before any JSON was parsed. axum’s default limit is 2 MB.',
    '<code>/boom</code> told the client only something went wrong. The real parse error is in the server log line under it.',
    '<code>/nope</code> matched no route, so <code>fallback</code> answered with the same JSON shape instead of an empty 404.'])}
{table(['Status', 'Use it for'], [
    ['400 Bad Request', 'the request itself is broken: bad JSON, bad path or query'],
    ['401 Unauthorized', 'who are you: no login or a bad token (auth chapter)'],
    ['403 Forbidden', 'we know you, but you may not do this'],
    ['404 Not Found', 'no such thing'],
    ['409 Conflict', 'clashes with the current state: out of stock, email taken'],
    ['413 Payload Too Large', 'body over the limit'],
    ['415 Unsupported Media Type', 'wrong content type'],
    ['422 Unprocessable Entity', 'valid JSON that breaks a rule'],
    ['500 Internal Server Error', 'our bug. Log the details, hide them from the client'],
])}
{note('Map errors where they happen with map_err and the question mark. Avoid unwrap in handlers: a panic in a handler only kills that request in axum, but the client gets a bare connection close instead of your JSON.', 'tip')}
''', kw=['IntoResponse', 'AppError', 'Result', 'error handling', 'JsonRejection', 'FromRequest derive', 'DefaultBodyLimit', '413', '409', 'fallback'])

K.lesson('layers', 'Tower layers: timeouts, CORS and tracing', f'''
{talk('Layers are like the layers of an onion around your handler. The request passes through each layer on the way in, the handler cooks, and the response passes back through the same layers on the way out. In ServiceBuilder the first layer you list is the outermost, so it sees the request first and the response last. A request id layer gives every request a name, a trace layer writes one log line with the status and the time it took, a timeout layer gives up after a limit, and a CORS layer tells browsers which other websites may call you.')}
{local('layers', 'It writes log lines to the terminal. The /slow request waits one second for the timeout.')}
{viz('rslayers')}
{steps('Read the run', [
    'The first request sent its own x-request-id: order-42. SetRequestId kept it, the span shows it, and PropagateRequestId copied it onto the response.',
    'The log lines show the onion. stamp before, then the handler, then stamp after, then the trace line written last on the way out.',
    '<code>/slow</code> needed 3 seconds. After 1 second the timeout layer cancelled it and answered 408. The handler’s sleep never finished, so stamp after never ran.',
    'The OPTIONS request is a preflight, what a browser sends before a cross site POST. CorsLayer answered it with the allowed origin and methods. It never reached the handler.',
    'The page from evil.example still got 200 and the data. CORS does not block the server. The browser reads access-control-allow-origin, sees another site, and hides the answer from that page. curl ignores CORS completely.'])}
{scene('Deadlines stop small failures from spreading', '<p>The Google SRE book chapter <a href="https://sre.google/sre-book/addressing-cascading-failures/" target="_blank" rel="noopener">Addressing Cascading Failures</a> says it is usually wise to set a deadline. Without one, work for requests whose clients gave up long ago keeps using threads, memory and connections, and a short slowdown grows into an outage. It also says to pass the same deadline down to every call a request makes. A TimeoutLayer is the simplest deadline: no request lives longer than the limit you pick.</p>')}
<p>Layer order is checked by the compiler too. TimeoutLayer needs a response body it can create empty for its 408, so wrapping it around TraceLayer, whose body type cannot be made empty, does not compile:</p>
{local('wrongorder', 'It is meant to fail. Swap the two layers to fix it.')}
{compiler('The key line is the trait bound ResponseBody: Default is not satisfied, from Timeout. TimeoutLayer builds its own empty 408 response, so the body of everything inside it must have a Default value. Trace wraps the body in its own type that has none. Put TraceLayer outside TimeoutLayer, which is also what you want: the trace then logs the 408 too.')}
{table(['Layer (outside first)', 'On the way in', 'On the way out'], [
    ['SetRequestIdLayer', 'adds x-request-id if missing', ''],
    ['TraceLayer', 'opens a span, starts the clock', 'logs status and latency'],
    ['PropagateRequestIdLayer', '', 'copies x-request-id to the response'],
    ['TimeoutLayer', 'starts the alarm', 'answers 408 if it rang'],
    ['CorsLayer', 'answers preflight OPTIONS itself', 'adds access-control-allow-origin'],
    ['from_fn(stamp)', 'your code before next.run', 'your code after it'],
])}
{note('CORS is not security for your API. It only stops a browser page from reading answers. Anyone can call your API with curl or a script, so protect data with authentication, which is chapter A.3.', 'warn')}
''', kw=['tower', 'layer', 'ServiceBuilder', 'middleware', 'from_fn', 'TraceLayer', 'TimeoutLayer', '408', 'CorsLayer', 'CORS', 'preflight', 'request id', 'tracing', 'deadline'])

K.lesson('ship', 'Putting it together', f'''
{talk('You now have every piece of a production shaped app. Extractors that reject bad input before your code runs, a state struct with settings read once, one error type with a JSON shape, and a stack of layers for ids, tracing, deadlines and CORS. The next chapters add a real Postgres database and safe logins, then tests and shipping.')}
{versus('Demo app or production app', ['Concern', 'Demo', 'Production'], [
    ['Bad input', 'unwrap and crash', 'extractors reject, one error JSON shape'],
    ['Settings', 'written in the code', 'read from the environment once, fail fast'],
    ['Slow work', 'waits for ever', 'TimeoutLayer, a deadline for every request'],
    ['Logs', 'println', 'tracing spans with a request id'],
    ['Browsers', 'anything goes', 'CorsLayer with an exact list of origins'],
    ['Big bodies', 'read whatever comes', 'DefaultBodyLimit'],
], 'Each production row is a few lines of axum or tower-http, and each one is there because a real service needed it.')}
{lab('the diner API', '<ol><li>Make a new project with the Cargo.toml of lesson 1 and paste the layers example into <code>src/main.rs</code>.</li><li>Add the <code>AppError</code> type and the <code>/orders</code> route from the errors example, and a <code>Config</code> read from <code>SHOP_NAME</code>.</li><li>Run it and send every curl command from this chapter. Check that every error is JSON with an error code.</li><li>Make the timeout 200 ms and the handler sleep 300 ms. See 408 and the latency in the log.</li><li>Add a second origin to CorsLayer with <code>AllowOrigin::list</code> and test both with curl and an Origin header.</li><li>Stretch: log a warning from your own middleware for every response slower than 500 ms.</li></ol>')}
{ladder(
    '<p>A handler gets its inputs from extractors. If an input is wrong, axum answers with an error and your code never runs.</p>',
    '<p>Parts extractors first, the body extractor last. Shared settings live in a cloned AppState of Arcs. One error enum implements IntoResponse.</p>',
    '<p>Layers wrap the app like an onion, outermost first in ServiceBuilder. TraceLayer for logs with a request id, TimeoutLayer for deadlines, CorsLayer for browsers, DefaultBodyLimit for size.</p>',
    '<p>Write your own extractors with FromRequestParts (the auth chapter does), your own tower Layer and Service when from_fn is not enough, propagate deadlines to downstream calls, and export traces with OpenTelemetry (chapter A.5).</p>')}
''', kw=['production checklist', 'lab', 'diner API', 'AllowOrigin'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Extractors</b> read the request in argument order. Parts first, the body extractor last. Failures answer 400, 413, 415 or 422 before your code runs.',
    '<b>#[debug_handler]</b> turns the long Handler error into a clear message.',
    '<b>AppState</b> holds cheap Arcs, is cloned per request, and FromRef gives handlers one piece of it.',
    '<b>One error enum</b> with IntoResponse, a single JSON shape, internal details only in the log.',
    '<b>Tower layers</b> wrap the app: request id, TraceLayer, TimeoutLayer with a 408, CorsLayer. CORS is for browsers, not access control.'],
    'Axum in production A.2: a real Postgres database with sqlx.')}
{files('Three tasks without crates: pick the rejection status for a request, order the layers of a stack, and cap a page size safely.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which extractor reads the JSON body of a request?', ['Path', 'Query', 'Json', 'State'], 2, 'The body.', 'Path and Query read the URL.')
K.quiz('e', 'What does a TimeoutLayer do when the handler is too slow?', ['Waits longer', 'Cancels it and answers with an error status such as 408', 'Restarts the server', 'Retries the handler'], 1, 'It gives up.', 'with_status_code picks the status.')
K.quiz('e', 'Where should settings like the shop name come from in production?', ['Written in the code', 'Environment variables read at start up', 'The request body', 'A cookie'], 1, 'The environment.', 'Fail fast if one is missing.')
K.quiz('m', 'Why must Json be the last argument of a handler?', ['It is the slowest', 'It consumes the body, which can be read only once', 'Alphabetical order', 'It is not required'], 1, 'The body is a stream.', 'FromRequest for the last one, FromRequestParts for the rest.')
K.quiz('m', 'Valid JSON arrives but a required field is missing. What does Json answer?', ['400', '415', '422', '500'], 2, '422.', '400 is for text that is not JSON at all.')
K.quiz('m', 'A JSON request arrives with no content-type header. What does Json answer?', ['200', '400', '415', '422'], 2, 'Unsupported media type.', 'Json checks the header before it reads the body.')
K.quiz('m', 'In ServiceBuilder, which layer sees the request first?', ['The last one listed', 'The first one listed', 'The handler', 'They run at the same time'], 1, 'Outermost first.', 'And it sees the response last.')
K.quiz('m', 'What should a 500 error tell the client?', ['The full stack trace', 'The SQL that failed', 'Only that something went wrong, with the details in the server log', 'Nothing, close the connection'], 2, 'Hide internals.', 'Details help attackers more than users.')
K.quiz('h', 'A page on evil.example calls your API and CorsLayer only allows shop.example. What happens?', ['The server refuses with 403', 'The server answers, but the browser hides the answer from that page', 'The request never leaves the browser', 'The server crashes'], 1, 'The browser enforces it.', 'curl ignores CORS, so it is not access control.')
K.quiz('h', 'Why does the state hold Arc<Config> instead of Config?', ['Arc is faster to read', 'axum clones the state for every request, and cloning an Arc is only a counter increase', 'Config cannot be shared', 'It is required by serde'], 1, 'Cheap clones.', 'The data itself is never copied.')
K.quiz('h', 'Why does wrapping TimeoutLayer around TraceLayer fail to compile?', ['Timeout needs to make an empty 408 body, and the trace body type has no Default', 'Trace must always be last', 'Timeout needs tokio full', 'The layers have different crates'], 0, 'ResBody: Default.', 'Put Trace outside Timeout.')
K.quiz('x', 'Which Discord service did the February 2020 post describe moving from Go to Rust?', ['Voice', 'Read States', 'Search', 'Payments'], 1, 'Read States.', 'Its Go version had latency spikes about every two minutes from garbage collection.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'In the extract run, how many of the 7 requests got a 4xx status?', '4', 'Count 400, 415 and 422.', ['seven is not a u32: 400. No qty: 422.', 'No content type: 415. page=two: 400.', eq('4')], check=4)
K.calc('e', 'A client asks for per_page=500 and the server caps it at 50. How many times fewer rows does it send?', '10', 'Divide.', ['500 / 50.', 'The cap protects the database.', eq('10')], check=10)
K.calc('m', 'A handler sleeps 3000 ms behind a 1000 ms TimeoutLayer. How many ms does the client wait?', '1000', 'The alarm wins.', ['The timeout fires at 1000 ms.', 'The handler is cancelled.', eq('1000')], check=1000)
K.calc('m', 'DefaultBodyLimit::max(1024). The order body is about 2000 letters plus 20 bytes of JSON. How many bytes over the limit? Use 2020 bytes.', '996', 'Subtract.', ['2020 − 1024.', 'Any amount over gives 413.', eq('996')], check=996)
K.calc('m', 'A server has 200 requests in flight, each waiting on a stuck database. With no timeout, how many are still waiting after 60 s if 10 more arrive every second and none finish?', '800', 'Nothing leaves.', ['200 at the start.', '10 × 60 = 600 more.', eq('800')], check=800)
K.calc('h', 'With a 1 s timeout, the same 10 new requests a second each live at most 1 s. About how many are in flight at once? (Little’s law: in flight = arrival rate × time)', '10', 'L = λ × W.', ['λ = 10 per second.', 'W = 1 second at most.', eq('10')], check=10)
K.calc('h', 'Four layers are listed in ServiceBuilder: A, B, C, D. Counting the handler as one more stop, how many times does a request cross a layer boundary going in and coming out?', '8', 'In and out.', ['Going in it passes A, B, C, D: 4 crossings.', 'Coming out it passes D, C, B, A: 4 more.', eq('8')], check=8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('reject', 'e', 'Which rejection',
         '<p>Write <code>json_status(content_type: &amp;str, body_is_json: bool, fits: bool, size: usize, limit: usize) -&gt; u16</code> the way axum’s Json does it, checked in this order: size over limit gives 413, a content type that is not <code>application/json</code> gives 415, a body that is not JSON gives 400, JSON that does not fit the struct gives 422, otherwise 200.</p>',
         '''
fn json_status(content_type: &str, body_is_json: bool, fits: bool, size: usize, limit: usize) -> u16 {
    todo!()
}
''', [('json_status("application/json", true, true, 10, 1024)', '200'), ('json_status("text/plain", true, true, 10, 1024)', '415'),
      ('json_status("application/json", false, true, 10, 1024)', '400'), ('json_status("application/json", true, false, 10, 1024)', '422'),
      ('json_status("application/json", true, true, 2020, 1024)', '413')],
         '''
fn json_status(content_type: &str, body_is_json: bool, fits: bool, size: usize, limit: usize) -> u16 {
    if size > limit {
        413
    } else if content_type != "application/json" {
        415
    } else if !body_is_json {
        400
    } else if !fits {
        422
    } else {
        200
    }
}
''', 'One if else chain, in the order of the rules.', '<p>Knowing which status means what lets you read a client bug report in seconds: 415 is a missing header, 422 is a missing field.</p>')
K.assign('onion', 'm', 'Trace the onion',
         '<p>Layers are listed outermost first. Write <code>onion(layers: &amp;[&amp;str]) -&gt; Vec&lt;String&gt;</code> that returns the visit order of a request and its response: each layer name with <code>" in"</code> from first to last, then <code>"handler"</code>, then each name with <code>" out"</code> from last to first.</p>',
         '''
fn onion(layers: &[&str]) -> Vec<String> {
    todo!()
}
''', [('onion(&["trace", "timeout"])', '["trace in", "timeout in", "handler", "timeout out", "trace out"]'), ('onion(&[])', '["handler"]'),
      ('onion(&["id"]).len()', '3')],
         '''
fn onion(layers: &[&str]) -> Vec<String> {
    let mut v: Vec<String> = layers.iter().map(|l| format!("{l} in")).collect();
    v.push("handler".to_string());
    v.extend(layers.iter().rev().map(|l| format!("{l} out")));
    v
}
''', 'map, push, then the same map on a reversed iterator.', '<p>This is exactly the order the log lines of the layers example came out in.</p>')
K.assign('page', 'h', 'A safe page window',
         '<p>Write <code>window(page: Option&lt;u32&gt;, per_page: Option&lt;u32&gt;, max: u32) -&gt; (u64, u64)</code> returning (offset, limit) for SQL. Page defaults to 1 and a page of 0 counts as 1. per_page defaults to 10, at least 1 and at most max. offset = (page minus 1) × limit, computed in u64 so a huge page number cannot overflow.</p>',
         '''
fn window(page: Option<u32>, per_page: Option<u32>, max: u32) -> (u64, u64) {
    todo!()
}
''', [('window(None, None, 50)', '(0, 10)'), ('window(Some(3), Some(20), 50)', '(40, 20)'), ('window(Some(2), Some(500), 50)', '(50, 50)'),
      ('window(Some(0), Some(0), 50)', '(0, 1)'), ('window(Some(4294967295), Some(50), 50)', '(214748364700, 50)')],
         '''
fn window(page: Option<u32>, per_page: Option<u32>, max: u32) -> (u64, u64) {
    let page = page.unwrap_or(1).max(1) as u64;
    let limit = per_page.unwrap_or(10).clamp(1, max) as u64;
    ((page - 1) * limit, limit)
}
''', 'unwrap_or, then max and clamp, then widen to u64 before multiplying.', '<p>Clamping client numbers stops one request from asking the database for millions of rows, and widening first stops an overflow panic.</p>')

K.must('Extractors', 'Parts extractors (Path, Query, HeaderMap, State) first, one body extractor (Json, String) last. Rejections answer 400, 413, 415, 422.')
K.must('debug_handler', 'Add #[debug_handler] when a handler gives the long trait Handler error.')
K.must('State', 'One Clone AppState of Arcs, settings read from the environment once, FromRef for parts.')
K.must('Errors', 'One error enum with IntoResponse and a JSON shape. Log internal details, hide them from clients.')
K.must('Layers', 'ServiceBuilder lists the outermost first. TraceLayer outside TimeoutLayer::with_status_code. CorsLayer is for browsers only.')

T = K.topic(
    slug='rs-axum-app', topic='rs-axum-app', step=(1, 'Build the service', 'rs-ax1', 'An Axum app with real errors, layers, a database and logins.', 'Advanced'),
    title='A production Axum app: extractors, state, errors and layers', short='Axum app', badge='A.1', minutes=75,
    lead='Read requests safely with extractors in the right order, share settings with AppState and FromRef, answer every error in one JSON shape with IntoResponse, and wrap the app in tower layers for request ids, tracing, timeouts and CORS, all on a real running server.',
    desc='Axum 0.8.9 production, extractors, FromRequestParts, FromRequest, rejection, debug_handler, State, FromRef, AppState, IntoResponse, AppError, JsonRejection, DefaultBodyLimit, fallback, tower ServiceBuilder, tower-http TraceLayer, TimeoutLayer, CorsLayer, request id, middleware from_fn, tracing, 408, 413, 415, 422',
    summary='Extractors in order, AppState, one error type, tower layers.',
    keywords=['axum', 'extractors', 'IntoResponse', 'tower', 'TraceLayer', 'CORS'],
    recap='<p>A production Axum app rejects bad input with extractors before your code runs, shares cheap state, answers every error in one shape and wraps everything in layers for logs, deadlines and browsers.</p>',
    added='2026-12-25')
