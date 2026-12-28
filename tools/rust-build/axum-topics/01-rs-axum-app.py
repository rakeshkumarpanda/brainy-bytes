# Axum in production A.1: the service. Checked against the axum 0.8.9 source (extract docs: order of extractors,
# FromRequestParts and FromRequest, rejections, default body limit of 2 MB, the FromRequest derive with via and
# rejection, debug_handler from the macros feature), tower 0.5.3 ServiceBuilder, tower-http 0.7.1 (SetRequestIdLayer,
# TraceLayer, TimeoutLayer::with_status_code, CorsLayer, CatchPanicLayer) and tokio 1.55 (worker threads, spawn_blocking,
# at most 512 blocking threads). Stories: Discord, 4 February 2020, and Cloudflare, 18 November 2025.
# Every program is a real Cargo project (axumkit.py): built, started and called at build time.
from cvkit import ladder, note, deep, table, viz, eq
from coreaikit import versus, recap
from pykit import grow
from rskit import RKit, chapter, files, compiler, show, lab, see, ossteps
from axumkit import prog, serve, story, fill, spread, DEPS, PROFILE

chapter('rs-axum-app')
K = RKit()

SERVE = '''
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();'''

FIRST = '''
use axum::{Json, Router, routing::get};
use serde::Serialize;

#[derive(Serialize)]
struct Book {
    id: u32,
    title: &'static str,
    copies: u32,
}

async fn books() -> Json<Vec<Book>> {
    Json(vec![
        Book { id: 1, title: "The Rust Book", copies: 3 },
        Book { id: 2, title: "Dune", copies: 1 },
    ])
}

// builds the whole service, without opening a port
fn app() -> Router {
    Router::new()
        .route("/health", get(|| async { "ok" }))
        .route("/books", get(books))
}

#[tokio::main]
async fn main() {''' + SERVE + '''
    println!("listening on {}", listener.local_addr().unwrap());
    axum::serve(listener, app()).await.unwrap();
}
'''

EXTRACT = '''
use axum::{
    Json, Router,
    extract::{Path, Query},
    http::HeaderMap,
    routing::{get, post},
};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Paging {
    page: Option<u32>,
    per_page: Option<u32>,
}

#[derive(Deserialize)]
struct NewLoan {
    member: String,
    days: u32,
}

async fn lend(
    Path(book): Path<u32>,        // from the path
    Query(p): Query<Remind>,      // from the text after the question mark
    headers: HeaderMap,           // from the head of the request
    Json(loan): Json<NewLoan>,    // from the body, and therefore last
) -> Json<Value> {
    let client = headers.get("user-agent").and_then(|v| v.to_str().ok()).unwrap_or("unknown");
    Json(json!({
        "book": book, "member": loan.member, "days": loan.days,
        "remind": p.remind.unwrap_or(false), "client": client,
    }))
}

#[derive(Deserialize)]
struct Remind {
    remind: Option<bool>,
}

async fn list(Query(p): Query<Paging>) -> String {
    let page = p.page.unwrap_or(1);
    let per_page = p.per_page.unwrap_or(10).min(50); // the client may ask, we decide
    format!("page {page}, {per_page} books on it")
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/books", get(list))
        .route("/books/{id}/loans", post(lend));''' + SERVE + '''
    axum::serve(listener, app).await.unwrap();
}
'''

ORDER = '''
use axum::{Json, Router, debug_handler, extract::Path, routing::post};
use serde::Deserialize;

#[derive(Deserialize)]
struct NewLoan {
    member: String,
}

#[debug_handler]
async fn lend(Json(loan): Json<NewLoan>, Path(book): Path<u32>) -> String {
    format!("book {book} goes to {}", loan.member)
}

fn main() {
    let _app: Router = Router::new().route("/books/{id}/loans", post(lend));
}
'''

OWN = '''
use axum::{
    Router,
    extract::{FromRequestParts, Query},
    http::{StatusCode, request::Parts},
    routing::get,
};
use serde::Deserialize;

/// Which part of a long list the client wants. Always between 1 and 50 rows.
struct Page {
    limit: u32,
    offset: u32,
}

#[derive(Deserialize)]
struct RawPage {
    page: Option<u32>,
    per_page: Option<u32>,
}

impl<S: Send + Sync> FromRequestParts<S> for Page {
    type Rejection = (StatusCode, String);

    async fn from_request_parts(parts: &mut Parts, state: &S) -> Result<Self, Self::Rejection> {
        let Query(raw) = Query::<RawPage>::from_request_parts(parts, state)
            .await
            .map_err(|e| (StatusCode::BAD_REQUEST, format!("bad paging: {}", e.body_text())))?;
        let limit = raw.per_page.unwrap_or(10).clamp(1, 50);
        let page = raw.page.unwrap_or(1).clamp(1, 10_000);
        Ok(Page { limit, offset: (page - 1) * limit })
    }
}

async fn books(page: Page) -> String {
    format!("books: LIMIT {} OFFSET {}", page.limit, page.offset)
}

async fn members(page: Page) -> String {
    format!("members: LIMIT {} OFFSET {}", page.limit, page.offset)
}

#[tokio::main]
async fn main() {
    let app = Router::new().route("/books", get(books)).route("/members", get(members));''' + SERVE + '''
    axum::serve(listener, app).await.unwrap();
}
'''

STATE_CFG = '''
use std::{collections::HashMap, sync::{Arc, RwLock, atomic::AtomicU64}};

use axum::extract::FromRef;

/// The settings. Read once when the program starts, never changed afterwards.
pub struct Config {
    pub name: String,
    pub max_days: u32,
}

impl Config {
    pub fn from_env() -> Result<Config, String> {
        let name = std::env::var("LIBRARY_NAME").map_err(|_| "LIBRARY_NAME is not set")?;
        let days = std::env::var("MAX_DAYS").unwrap_or_else(|_| "28".into());
        let max_days = days.parse().map_err(|_| format!("MAX_DAYS must be a number, not {days:?}"))?;
        Ok(Config { name, max_days })
    }
}

/// What all requests share. Cloned for each request, so it holds only cheap handles.
#[derive(Clone)]
pub struct AppState {
    pub config: Arc<Config>,
    pub visits: Arc<AtomicU64>,
    pub shelf: Arc<RwLock<HashMap<u32, u32>>>, // book id -> copies on the shelf
}

impl FromRef<AppState> for Arc<Config> {
    fn from_ref(state: &AppState) -> Self {
        state.config.clone()
    }
}
'''

STATE_MAIN = '''
mod state;

use std::sync::{Arc, RwLock, atomic::{AtomicU64, Ordering}};

use axum::{Router, extract::{Path, State}, http::StatusCode, routing::{get, post}};
use state::{AppState, Config};

async fn home(State(s): State<AppState>) -> String {
    let n = s.visits.fetch_add(1, Ordering::Relaxed) + 1;
    format!("Welcome to {}. You are visitor {n}.", s.config.name)
}

async fn rules(State(config): State<Arc<Config>>) -> String {
    format!("You may keep a book for {} days.", config.max_days)
}

async fn lend(State(s): State<AppState>, Path(id): Path<u32>) -> (StatusCode, String) {
    let mut shelf = s.shelf.write().unwrap();
    match shelf.get_mut(&id) {
        None => (StatusCode::NOT_FOUND, "no such book".into()),
        Some(0) => (StatusCode::CONFLICT, "all copies are lent".into()),
        Some(copies) => {
            *copies -= 1;
            (StatusCode::CREATED, format!("yours, {copies} left"))
        }
    }
} // the lock is released here

#[tokio::main]
async fn main() {
    let config = Config::from_env().unwrap_or_else(|e| {
        eprintln!("bad settings: {e}");
        std::process::exit(1);
    });
    let state = AppState {
        config: Arc::new(config),
        visits: Arc::new(AtomicU64::new(0)),
        shelf: Arc::new(RwLock::new([(1, 3), (2, 1)].into())),
    };
    let app = Router::new()
        .route("/", get(home))
        .route("/rules", get(rules))
        .route("/books/{id}/loans", post(lend))
        .with_state(state);''' + SERVE + '''
    axum::serve(listener, app).await.unwrap();
}
'''

ERROR_RS = '''
use axum::{
    Json,
    extract::{FromRequest, rejection::JsonRejection},
    http::StatusCode,
    response::{IntoResponse, Response},
};
use serde_json::json;

/// Everything that can go wrong in a handler.
#[derive(Debug)]
pub enum AppError {
    NotFound(&'static str),
    NoCopies { title: String },
    Invalid(String),
    BadBody(StatusCode, String),
    Internal(String),
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let (status, code, message) = match self {
            AppError::NotFound(what) => (StatusCode::NOT_FOUND, "not_found", format!("no such {what}")),
            AppError::NoCopies { title } => (StatusCode::CONFLICT, "no_copies", format!("all copies of {title} are lent")),
            AppError::Invalid(m) => (StatusCode::UNPROCESSABLE_ENTITY, "invalid", m),
            AppError::BadBody(status, m) => (status, "bad_body", m),
            AppError::Internal(detail) => {
                tracing::error!(detail, "internal error");
                (StatusCode::INTERNAL_SERVER_ERROR, "internal", "something went wrong on our side".into())
            }
        };
        (status, Json(json!({ "error": code, "message": message }))).into_response()
    }
}

impl From<JsonRejection> for AppError {
    fn from(r: JsonRejection) -> Self {
        AppError::BadBody(r.status(), r.body_text())
    }
}

impl From<std::num::ParseIntError> for AppError {
    fn from(e: std::num::ParseIntError) -> Self {
        AppError::Internal(format!("the counter file is broken: {e}"))
    }
}

/// Like axum's Json, but a bad body becomes an AppError.
#[derive(FromRequest)]
#[from_request(via(Json), rejection(AppError))]
pub struct AppJson<T>(pub T);
'''

ERROR_MAIN = '''
mod error;

use std::{collections::HashMap, sync::{Arc, RwLock}};

use axum::{Json, Router, extract::{DefaultBodyLimit, Path, State}, http::StatusCode, routing::{get, post}};
use error::{AppError, AppJson};
use serde::{Deserialize, Serialize};

#[derive(Clone, Serialize)]
struct Book {
    id: u32,
    title: String,
    copies: u32,
}

type Shelf = Arc<RwLock<HashMap<u32, Book>>>;

#[derive(Deserialize)]
struct NewLoan {
    member: String,
    days: u32,
}

async fn book(State(shelf): State<Shelf>, Path(id): Path<u32>) -> Result<Json<Book>, AppError> {
    let shelf = shelf.read().map_err(|_| AppError::Internal("the lock is poisoned".into()))?;
    let book = shelf.get(&id).ok_or(AppError::NotFound("book"))?;
    Ok(Json(book.clone()))
}

async fn lend(
    State(shelf): State<Shelf>,
    Path(id): Path<u32>,
    AppJson(loan): AppJson<NewLoan>,
) -> Result<(StatusCode, String), AppError> {
    if !(1..=28).contains(&loan.days) {
        return Err(AppError::Invalid("days must be between 1 and 28".into()));
    }
    let mut shelf = shelf.write().map_err(|_| AppError::Internal("the lock is poisoned".into()))?;
    let book = shelf.get_mut(&id).ok_or(AppError::NotFound("book"))?;
    if book.copies == 0 {
        return Err(AppError::NoCopies { title: book.title.clone() });
    }
    book.copies -= 1;
    Ok((StatusCode::CREATED, format!("{} has {} for {} days", loan.member, book.title, loan.days)))
}

async fn visitors() -> Result<String, AppError> {
    let n: u32 = "12x".parse()?; // stands for a broken file on our own disk
    Ok(format!("{n} visitors"))
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt().without_time().with_target(false).init();
    let dune = Book { id: 2, title: "Dune".into(), copies: 1 };
    let app = Router::new()
        .route("/books/{id}", get(book))
        .route("/books/{id}/loans", post(lend))
        .route("/visitors", get(visitors))
        .fallback(|| async { AppError::NotFound("page") })
        .layer(DefaultBodyLimit::max(1024))
        .with_state(Arc::new(RwLock::new(HashMap::from([(2, dune)]))));''' + SERVE + '''
    axum::serve(listener, app).await.unwrap();
}
'''

PANIC = '''
use axum::{Router, routing::get};
use tower_http::catch_panic::CatchPanicLayer;

async fn broken() -> String {
    let copies: Result<u32, _> = "many".parse::<u32>();
    format!("{} copies", copies.unwrap())
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/caught", get(broken))
        .layer(CatchPanicLayer::new()) // covers only the routes above this line
        .route("/bare", get(broken))
        .route("/health", get(|| async { "ok" }));''' + SERVE + '''
    axum::serve(listener, app).await.unwrap();
}
'''

LAYERS = '''
use std::time::Duration;

use axum::{
    Router,
    extract::Request,
    http::{HeaderName, HeaderValue, Method, StatusCode},
    middleware::{self, Next},
    response::Response,
    routing::get,
};
use tower::ServiceBuilder;
use tower_http::{
    cors::CorsLayer,
    request_id::{MakeRequestUuid, PropagateRequestIdLayer, SetRequestIdLayer},
    timeout::TimeoutLayer,
    trace::{DefaultOnResponse, TraceLayer},
};
use tracing::{Level, info, info_span};

// a layer of our own: what stands before next.run happens on the way in, the rest on the way out
async fn announce(req: Request, next: Next) -> Response {
    info!("our layer, on the way in");
    let res = next.run(req).await;
    info!(status = res.status().as_u16(), "our layer, on the way out");
    res
}

async fn books() -> &'static str {
    info!("the handler works");
    "Dune, The Rust Book"
}

async fn report() -> &'static str {
    tokio::time::sleep(Duration::from_secs(5)).await; // a database that does not answer
    "never sent"
}

fn app() -> Router {
    let id = HeaderName::from_static("x-request-id");
    let shop = HeaderValue::from_static("https://library.example");
    let layers = ServiceBuilder::new() // first line = outermost layer
        .layer(SetRequestIdLayer::new(id.clone(), MakeRequestUuid))
        .layer(
            TraceLayer::new_for_http()
                .make_span_with(|r: &Request| {
                    let id = r.headers().get("x-request-id").and_then(|v| v.to_str().ok()).unwrap_or("-");
                    info_span!("request", id, method = %r.method(), path = r.uri().path())
                })
                .on_response(DefaultOnResponse::new().level(Level::INFO)),
        )
        .layer(PropagateRequestIdLayer::new(id))
        .layer(TimeoutLayer::with_status_code(StatusCode::GATEWAY_TIMEOUT, Duration::from_secs(1)))
        .layer(CorsLayer::new().allow_origin(shop).allow_methods([Method::GET, Method::POST]))
        .layer(middleware::from_fn(announce));

    Router::new().route("/books", get(books)).route("/report", get(report)).layer(layers)
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt().without_time().with_target(false).init();''' + SERVE + '''
    axum::serve(listener, app()).await.unwrap();
}
'''

BLOCK = '''
use std::time::Duration;

use axum::{Router, routing::get};

/// Hard work for the processor or an old library that knows no async: the thread is busy.
fn make_pdf() -> &'static str {
    std::thread::sleep(Duration::from_millis(300));
    "the pdf"
}

async fn waiting() -> &'static str {
    tokio::time::sleep(Duration::from_millis(300)).await; // gives the thread back while it waits
    "a slow answer from the database"
}

async fn blocking() -> &'static str {
    make_pdf() // keeps the thread, no other request can use it
}

async fn moved() -> &'static str {
    tokio::task::spawn_blocking(make_pdf).await.unwrap() // on a thread made for this
}

#[tokio::main(worker_threads = 2)]
async fn main() {
    let app = Router::new()
        .route("/waiting", get(waiting))
        .route("/blocking", get(blocking))
        .route("/moved", get(moved))
        .route("/health", get(|| async { "ok" }));''' + SERVE + '''
    axum::serve(listener, app).await.unwrap();
}
'''

APPPATH = '''
use axum::{
    Json, Router,
    extract::{FromRequestParts, Path, rejection::PathRejection},
    http::StatusCode,
    response::{IntoResponse, Response},
    routing::get,
};
use serde_json::json;

struct AppError(StatusCode, String);

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        (self.0, Json(json!({ "error": "bad_path", "message": self.1 }))).into_response()
    }
}

impl From<PathRejection> for AppError {
    fn from(r: PathRejection) -> Self {
        AppError(r.status(), r.body_text())
    }
}

#[derive(FromRequestParts)]
#[from_request(via(Path), rejection(AppError))]
struct AppPath<T>(T);

async fn book(AppPath(id): AppPath<u32>) -> String {
    format!("book {id}")
}

#[tokio::main]
async fn main() {
    let app = Router::new().route("/books/{id}", get(book));''' + SERVE + '''
    axum::serve(listener, app).await.unwrap();
}
'''

LOAN = {'member': 'asha', 'days': 14}

K.lesson('why', 'From a demo to a service people depend on', fill('''
<p>Every town has somebody who lends books to friends. The books stand in the living room. A friend takes one, says thanks, and brings it back some day. Nothing is written down and it works for years. Then the town asks this person to run the public library. Now strangers come in, forty at a time. Some fill in the form wrongly. Two people want the last copy at the same moment. Somebody asks what happened to a book in March. The love for books is the same, but nearly everything around the lending has to be built anew.</p>
<p>A web service goes through the same change. In the living room it is a <b>demo</b>: one person sends good requests to a program on his own laptop. In the town it is a <b>production service</b>: a program that strangers rely on, day and night, while nobody is watching the screen. The comparison fails in one respect. A librarian who is overrun gets slower and says sorry. A program does exactly what was written, forty times a second, also when it is wrong.</p>
<h3>What this part of the course builds</h3>
<p>We build that library as one program, and it grows through five chapters. In this chapter it learns to read requests, to share its settings, to answer mistakes politely and to give up on work that takes too long. The second chapter puts the books into PostgreSQL. The third gives the members a login. The fourth writes tests, and the fifth makes the program ready for a real server, with logs, metrics and a clean stop.</p>
<p>You should have met Axum once before. <b>Axum</b> is a library for web services in Rust. A <b>route</b> joins an address such as <code>/books</code> with a function, and this function is called a <b>handler</b>. If these words are new, read the two chapters below first. If you only need a reminder, the first program will do.</p>
[[seeweb]]
[[seeasync]]
<h3>The smallest honest version</h3>
<p>The program below has two routes. One lists books and one says ok. Before you look at the answers, guess what happens for an address that does not exist, and for a method that the route does not know. We wrote no code for either.</p>
[[first]]
<p>The list came back as <b>JSON</b>, the text format with braces that nearly all programs can read. The handler never made this text. It returned <code>Json</code> around a list of <code>Book</code>, and the line <code>derive(Serialize)</code> had told the compiler to write the conversion. That is the first thing to notice about Axum: a handler returns a value, and the library turns the value into a response.</p>
<p>The misspelled address <code>/boks</code> got 404 with nothing else in it. The DELETE got 405, which means that the address exists but not with this method, and the header <code>allow</code> lists the methods that would work. Both answers are correct, but a client that expects JSON will stumble over the empty body. We repair this in the lesson on errors.</p>
<h3>Why the routes live in their own function</h3>
<p>Look at the function <code>app</code>. It builds the whole service and returns it, and it does not open a network port. <code>main</code> takes this service and connects it to the world. The split costs nothing today. In the testing chapter it will be the most valuable line of the project, because a test can call <code>app()</code> and send requests to it without any network. Get used to this shape from the start.</p>
<h3>What happens when a request comes in</h3>
<p>The port is opened by <code>TcpListener::bind</code>. From then on the operating system collects connections, and <code>axum::serve</code> accepts them one after the other. For each connection it starts a <b>task</b>. A task is a small piece of work that Tokio, the engine below Axum, runs together with thousands of others on a few threads. The task reads the bytes of the request, and the router compares the address with its routes. The router keeps them in a tree and not in a list, so a hundred routes are searched nearly as fast as two. Then the handler runs, its return value becomes bytes, and the task waits for the next request on the same connection.</p>
<p>One consequence matters for all that follows. Handlers of different people run at the same time in one process. They share memory, they can block each other, and one that never ends holds on to its connection forever. A demo with one user never shows any of this.</p>
[[story]]
<p>This is the kind of service for which people choose Rust: small, always busy, and asked to be steady. The language alone does not give you that, though. A Rust service without a time limit hangs just as well as any other. If a service has ten users inside your company and lives for a month, a simpler language may be the better choice, since Rust asks for more thinking time per feature.</p>
<h3>Set up your machine</h3>
[[os]]
[[cargo]]
<p>The list looks long because it already holds the crates of all five chapters. Copy it once and leave it alone. The first build takes a minute or two, later builds only compile your own code.</p>
<p>To take with you: a production service is mostly about the requests that go wrong. Build the routes in a function of their own, and let <code>main</code> do no more than read settings and open the port.</p>
''', seeweb=see('rust', 'rs-web', 'Web services in Rust, the first steps', 'Routes, handlers, Path, Query, Json and status codes from zero.'),
 seeasync=see('rust', 'rs-async', 'Async and Tokio', 'What await does and what a task is.'),
 first=serve('first', {'src/main.rs': FIRST}, [{'path': '/health', 'note': 'A small address that only says the program is alive.'}, {'path': '/books'}, {'path': '/boks', 'note': 'A typing mistake.'}, {'m': 'DELETE', 'path': '/books', 'note': 'The address exists, this method does not.'}],
   notes={'src/main.rs': {'#[derive(Serialize)]': 'serde writes the code that turns a Book into JSON.', 'async fn books()': 'A handler. It returns a value, and axum makes a response of it.',
     'fn app() -> Router': 'The service without a network. Tests will use it.', 'TcpListener::bind': 'Opens the port. 127.0.0.1 means that only this computer can connect.', 'axum::serve': 'Accepts connections until the program is stopped.'}},
   title='The library, first version'),
 story=story('Discord and the spikes every two minutes', '4 February 2020, Discord', '<p>Discord runs a service named Read States. It knows for each person which messages are already read, so it works on every message that is sent or opened. The version in Go was fast on average, but about every two minutes its answers became slow for a moment. The team found the cause in the garbage collector, which had to look through a huge memory store again and again. They wrote the service anew in Rust with Tokio. The spikes were gone, and after some tuning the new version was better in speed, processor time and memory.</p>', 'https://discord.com/blog/why-discord-is-switching-from-go-to-rust'),
 os=ossteps('Install Rust and curl',
    '<ol><li>Open Terminal and run <code>curl --proto \'=https\' --tlsv1.2 -sSf https://sh.rustup.rs | sh</code>.</li><li>Open a new terminal and check <code>rustc --version</code>. This page was built with 1.101.0.</li><li>curl is already there. The option <code>--json</code> needs curl 7.82 or newer, see <code>curl --version</code>.</li></ol>',
    '<ol><li>Download and run <code>rustup-init.exe</code> from rustup.rs. Accept the Visual Studio C++ build tools that it asks for.</li><li>Open a new PowerShell and check <code>rustc --version</code>.</li><li>Type <code>curl.exe</code> and not <code>curl</code>. In PowerShell put the JSON into a file and send it with <code>--json "@loan.json"</code>, because its quoting rules differ.</li></ol>',
    '<ol><li>Run <code>curl --proto \'=https\' --tlsv1.2 -sSf https://sh.rustup.rs | sh</code>, then <code>source ~/.cargo/env</code>.</li><li>You also need a linker: <code>sudo apt install build-essential</code> on Ubuntu or Debian, <code>sudo dnf install gcc</code> on Fedora.</li><li>Check <code>rustc --version</code> and <code>curl --version</code>.</li></ol>',
    '<ol><li>Turn on the Linux development environment in Settings, then follow the Linux steps in its terminal.</li></ol>'),
 cargo=show('Cargo.toml for all five chapters', '[package]\nname = "library"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]\n' + DEPS + '\n\n' + PROFILE,
    {7: 'The feature macros brings debug_handler, which you will need when the compiler gets cryptic.', 9: 'Tokio runs the tasks. test-util is for the testing chapter.', 11: 'tower is the general idea of a layer.', 12: 'tower-http has ready made layers, one feature for each.', 13: 'tracing writes log lines that know which request they belong to.', 17: 'The database of chapter 2.', 18: 'Passwords, chapter 3.', 30: 'Password hashing is slow on purpose. Without this line a debug build makes it many times slower still.'}, 'toml')),
 kw=['production', 'Axum', 'Router', 'handler', 'axum::serve', 'TcpListener', 'Discord', 'Read States', 'Cargo.toml', '404', '405', 'setup'])

K.lesson('extract', 'Extractors read the request for you', fill('''
<p>At the desk of the library a visitor hands over a slip. The librarian reads the shelf number on it, looks at the box for a reminder letter, glances at the member card, and then opens the envelope with the form inside. If the shelf number is a scribble she stops right there. She does not open the envelope, and she does not walk to the shelves.</p>
<p>An HTTP request is such a slip. It has a <b>head</b> with the method, the address and some headers, and it may have a <b>body</b>, which is the envelope. In Axum you do not read these parts yourself. You write down what you need as the arguments of the handler, and each argument has a type that knows how to fetch itself. Such a type is called an <b>extractor</b>. The picture fits well, except that a librarian can guess what a scribble means. An extractor never guesses.</p>
<h3>The chore that extractors remove</h3>
<p>Imagine doing it by hand. The address is a text, <code>/books/2/loans</code>. You cut it at the slashes, take the third piece, and try to make a number of it. If that fails you build a response with status 400. Then you search the text after the question mark. Then you wait for the body, check its size, check that it claims to be JSON, parse it, and look for each field. For one handler that is about forty lines, and every one of them is about broken input. With thirty handlers somebody will forget one check, and that is where the service falls over.</p>
<p>With extractors the same forty lines become four arguments, and nobody can forget the check, because without it there is no value.</p>
[[viz]]
<p>The animation shows the order. The arguments are filled from the first to the last, and the first one that says no ends everything. For the word <code>two</code> in the path you saw 400, and the body was never looked at. The answer of an extractor that says no is called its <b>rejection</b>. It is a complete response, written by Axum, and your handler does not even learn that somebody was there.</p>
<h3>The real desk</h3>
<p>Here is the handler from the picture, and a second one that lists books. The requests start with good ones and get worse. Look at the last three closely, since they are all about the same body.</p>
[[extract]]
<p>Take the third request and follow it by hand. The path pattern is <code>/books/{id}/loans</code> and the address is <code>/books/2/loans</code>, so <code>Path</code> receives the text 2 and turns it into the number 2. After the question mark stands <code>remind=true</code>, which fits into the field <code>remind</code>. The header <code>user-agent</code> says which program is calling, here kiosk/1.0. The body becomes a <code>NewLoan</code> with a member and 14 days. All five values appear in the answer.</p>
<p>Then the mistakes. The word <code>two</code> cannot be a <code>u32</code>, so <code>Path</code> answers 400. A body without <code>days</code> is proper JSON that does not fit the struct, and the answer is 422 with the name of the missing field. The next request has a perfect body, and it gets 415. The reason is curl. With <code>-d</code> it labels the body as a form, and <code>Json</code> refuses to parse something that does not claim to be JSON. The last one has the right label but breaks off in the middle, and that is a 400.</p>
<p>These numbers are worth learning, because they tell you who has to do something. For 415 look at the headers of the client. For 422 look at the fields. For 400 look at the text itself.</p>
[[table]]
<h3>Never believe a number that a stranger picks</h3>
<p>The first request asked for 500 books per page and got 50. The type <code>u32</code> only promises that it is a number and not negative. Whether the number is sensible is your decision, and here it is made by <code>.min(50)</code>. Without that call one person could ask for four billion rows, and your service would try to fetch them. A type is a filter for the shape. The rule for the meaning is still yours.</p>
<p>The same is true for <code>Option</code>. The fields <code>page</code> and <code>per_page</code> are optional, so a request without them is fine and the handler picks a default. If you leave the word <code>Option</code> away, the field becomes required and every client that does not send it gets a 400. Think about this before you add a field to a service that is already used. A new required field breaks all old clients on the day of the release.</p>
<h3>How axum knows which extractor belongs where</h3>
<p>There is no configuration for all this. When the program is compiled, Axum has code for functions with zero to sixteen arguments, as long as each argument implements a certain trait. The compiler writes one version for your exact list of types. At run time nothing is looked up by name, there is no list of extractors to search. The price shows up elsewhere, in long error messages when a type does not fit, and the next lesson is about reading them.</p>
<p>The cost at run time is the cost of the work itself. Reading a path takes well under a microsecond. Parsing a body of a few hundred bytes takes a few. For large uploads do not use <code>Json</code> at all, because it holds the complete body in memory before it starts. By default Axum stops at 2 MB, and for a file you would read the body as a stream, piece by piece.</p>
<p>A common belief is that extractors validate the input. They check that a member is a text and days a number. They do not know that 400 days are too many, or that asha has a fine to pay. That kind of rule belongs into the handler, and the lesson on errors shows how to answer it.</p>
<p>In short: say what you need in the arguments, in the order in which it should be checked, and limit each number yourself. If a request is broken, your handler never runs.</p>
''', viz=viz('axvextract'),
 extract=serve('extract', {'src/main.rs': EXTRACT}, [
  {'path': '/books?page=2&per_page=500', 'note': 'More than we allow.'}, {'path': '/books?page=two'},
  {'m': 'POST', 'path': '/books/2/loans?remind=true', 'json': LOAN, 'h': {'user-agent': 'kiosk/1.0'}, 'note': 'Everything is right.'},
  {'m': 'POST', 'path': '/books/two/loans', 'json': LOAN, 'note': 'A word where a number belongs.'},
  {'m': 'POST', 'path': '/books/2/loans', 'json': {'member': 'asha'}, 'note': 'A field is missing.'},
  {'m': 'POST', 'path': '/books/2/loans', 'body': '{"member":"asha","days":14}', 'note': 'A perfect body with the wrong label. curl -d says that it is a form.'},
  {'m': 'POST', 'path': '/books/2/loans', 'body': '{"member":', 'h': {'content-type': 'application/json'}, 'note': 'The right label, and the text breaks off.'}],
  notes={'src/main.rs': {'page: Option<u32>': 'Option means that the client may leave it out.', 'Path(book): Path<u32>': 'The pattern on the left unpacks the value, so book is a plain number.', 'Json(loan): Json<NewLoan>': 'Reads the body. Only one extractor can do this, and it stands last.', '.min(50)': 'The client may ask, we decide.'}},
  title='Four extractors at the desk'),
 table=table(['Status', 'What it says', 'Where to look'], [
    ['400 Bad Request', 'A part cannot be read at all', 'the text of the address or the body'],
    ['413 Payload Too Large', 'The body is over the limit', 'the size, 2 MB when nothing is set'],
    ['415 Unsupported Media Type', 'The label is not JSON', 'the header content-type'],
    ['422 Unprocessable Entity', 'Readable, but it does not fit', 'names and types of the fields']])),
 kw=['extractor', 'Path', 'Query', 'HeaderMap', 'Json', 'rejection', '400', '413', '415', '422', 'content-type', 'Option', 'per_page limit'])

K.lesson('order', 'Why the body comes last, and an extractor of your own', fill('''
<p>Two people can read the address on an envelope, one after the other, as often as they like. The letter inside is different when it is written on ice. The first one who opens it reads it, and while he reads it melts. If three clerks need something from the envelope, the two who only need the address must go first, and the one who needs the letter goes last.</p>
<p>The body of a request is such a letter. It is not lying in memory when the handler is chosen. It is still arriving over the network, piece by piece, and each piece is handed out once. The head, on the other hand, has been read completely, because the router needed the address. The comparison only fails in the reason: ice melts by itself, while the body is gone because keeping it for a second reader would cost memory for every request, and nearly nobody needs that.</p>
<h3>Two traits for two kinds of reading</h3>
<p>Axum puts this difference into the types. A trait in Rust is a promise about what a type can do. <code>FromRequestParts</code> is the promise to build a value from the head alone. <code>FromRequest</code> is the promise to build it from the whole request, body included. <code>Path</code>, <code>Query</code>, <code>HeaderMap</code> and <code>State</code> give the first promise, <code>Json</code>, <code>String</code> and <code>Form</code> the second. A handler may have any number of the first kind, and at most one of the second, at the very end.</p>
<p>What happens if you do not know this? You get one of the most famous error messages of Axum. In the next program the two arguments are the wrong way round.</p>
[[orderrun]]
[[cc]]
<p>Read the message once more and remember its face. Whenever you see <code>the trait bound ... Handler ... is not satisfied</code>, one of the arguments or the return value does not fit. The message names no culprit, since the compiler only knows that the whole function is not a handler. Put <code>#[debug_handler]</code> above the function, compile again, and it points at the exact argument. The attribute adds nothing to a release build, so you may leave it there.</p>
<h3>The same four lines in every handler</h3>
<p>Now to the pleasant side of the traits: you can give the promise yourself. In the last lesson the handler for the list limited the page size. The library will soon have lists of members, of loans and of fines, and each needs the same limit. Copied four times it will be right three times. The one place where it was forgotten will be found by the person who asks for a million rows.</p>
<p>So we make a type <code>Page</code> that can only exist with sensible numbers. Databases want two values for a page: how many rows, called the limit, and how many to skip, called the offset. For page 3 with 20 rows each, two full pages come before it, so the offset is (3 − 1) × 20 = 40. The program calculates this in the extractor, and the handlers receive the finished result.</p>
[[own]]
<p>The second request shows our calculation, LIMIT 20 OFFSET 40. The third asked for a million rows and got 50. Page 0 does not exist, and <code>clamp</code> moved it to 1, so the offset is 0. The last one sent −1. That cannot be a <code>u32</code>, so the inner <code>Query</code> refused, and our code changed the text a little and passed it on with status 400.</p>
<h3>Reading the extractor line by line</h3>
<p><code>Parts</code> is the head of the request as a struct. The method gets it as <code>&amp;mut</code>, because some extractors want to take something out of it. The type after <code>Rejection</code> is what we answer when we say no. It can be anything that Axum can turn into a response, and a pair of a status and a text is the simplest such thing.</p>
<p>In the first line of the method we do not parse the query ourselves. We call the extractor <code>Query</code> that already exists. This is the usual way to write your own: take a ready made one, and add the rule of your house. The letter <code>S</code> stands for the type of the shared state, which this extractor does not use. In the auth chapter we write one that does. It will take the token from the headers, look the person up in the database and hand a <code>Member</code> to the handler.</p>
<p>That is the real reason to like this idea. A handler with <code>page: Page</code> in its arguments cannot be written without a limit. A handler with <code>member: Member</code> cannot be reached by somebody who is not logged in. The rule has moved from the memory of the programmer into the signature of the function, and the compiler checks signatures.</p>
<h3>What it costs and when to leave it</h3>
<p>An extractor of your own is about twenty lines. For a rule that occurs once, write the rule into the handler and be done. From the second use on it pays. Keep extractors small and boring. One that writes to the database or sends a mail surprises everybody who reads the handler, since in the argument list it looks harmless. And be careful with the order when one of them is expensive. If the login check asks the database, put it after the path, so that a broken address is turned away without any work.</p>
<p>People sometimes try to read the body in a layer first, for example to log it, and then wonder why the handler fails. The layer has eaten the body. If you really must look, collect the bytes, build a new request around them and pass that on. For big bodies this undoes all savings, so log the size and not the content. For private data that is the better idea anyway.</p>
<p>The lesson fits in two sentences. Many extractors may look at the head, only one may take the body, and it stands last. When two handlers need the same rule for their input, turn the rule into a type.</p>
''', orderrun=prog('order', {'src/main.rs': ORDER}, [('cargo build -q', 'cargo build')], want_error=True, title='Two arguments in the wrong order',
    sub=[(r"^    = note: the full name for the type.*\n", ''), (r"^    = note: consider using `--verbose`.*\n", ''), (r'^error: could not compile.*\n?', '')],
    notes={'src/main.rs': {'#[debug_handler]': 'Asks axum to check this function on its own and to explain what is wrong.', 'Json(loan): Json<NewLoan>, Path': 'The body is taken first. That is not allowed.'}}),
 cc=compiler('There are two errors with one cause. The first comes from <code>debug_handler</code> and says it in plain words: Json consumes the request body and must be the last argument. The second is what you would get without that attribute. It only says that your function is not a Handler, and its note even recommends the attribute. Fix it by swapping the two arguments.'),
 own=serve('own', {'src/main.rs': OWN}, [{'path': '/books', 'note': 'No wishes, so the defaults.'}, {'path': '/books?page=3&per_page=20'}, {'path': '/members?per_page=1000000', 'note': 'Another list, the same rule.'}, {'path': '/members?page=0'}, {'path': '/members?page=-1'}],
   notes={'src/main.rs': {'struct Page {': 'The finished value. Its fields are always inside the limits.', 'struct RawPage': 'What the client sent, still unchecked.', "impl<S: Send + Sync> FromRequestParts<S> for Page": 'The promise: a Page can be made from the head of any request.', 'type Rejection': 'What we answer when we say no.', 'Query::<RawPage>::from_request_parts': 'Use the ready made extractor, then add our rule.', 'clamp(1, 50)': 'Not below 1 and not above 50.', 'async fn books(page: Page)': 'This handler cannot forget the limit.'}},
   title='Page, an extractor of our own')),
 kw=['FromRequestParts', 'FromRequest', 'body last', 'debug_handler', 'Handler trait error', 'custom extractor', 'Page', 'limit and offset', 'clamp', 'Rejection'])

K.lesson('state', 'What all requests share', fill('''
<p>The library has one notice board. The opening hours hang on it, printed, and nobody ever writes on them. Next to it hangs a chalk board with the number of visitors today, and behind the desk is the drawer with the cards of all books. Every clerk can read the printed page at the same time as the others. For the chalk board one stroke is enough. But the drawer can only be used by one clerk at a time, or two of them will lend out the same card.</p>
<p>A web service has the same three kinds of shared things. Its <b>settings</b> are the printed page. A <b>counter</b> is the chalk board. Anything that is read, thought about and then changed is the drawer. All of them must live longer than a single request, so they cannot be variables of a handler. They live in the <b>state</b>. In a real library the clerks can shout across the room when something is strange. Threads cannot, so the rules for the drawer have to be exact.</p>
<h3>Global variables, and why we do not use them</h3>
<p>The quick way would be a global variable. Rust allows it, with some ceremony. But a global is reachable from everywhere, so nobody can see from a function what it uses. And in tests it becomes a real nuisance. Forty tests run at the same time in one process, and all of them would change the same drawer.</p>
<p>In Axum you make a struct, usually called <code>AppState</code>, and give it to the router with <code>with_state</code>. A handler that wants it asks with the extractor <code>State</code>. If a handler does not ask, its signature says so. And a test can build a fresh state for itself.</p>
<h3>A clone of a pointer</h3>
<p>Axum <b>clones</b> the state for each request, so that every handler has a value of its own. That sounds expensive and also wrong. If each request gets a copy, how can they share anything? The answer is <code>Arc</code>, a pointer that counts how many of it exist. Cloning an <code>Arc</code> makes one more pointer to the same thing. The thing itself is not copied. The animation compares this with a state that holds the map directly.</p>
[[viz]]
<p>With the <code>Arc</code> the shelf went down with each loan. Without it every request took a copy from its own private map, answered 201, and threw the map away. The code compiled, no error appeared, and the shelf was full forever. Keep this in mind when a change seems to vanish: look for data in the state that is not behind an <code>Arc</code>.</p>
<h3>The three kinds in code</h3>
<p>The program has two files. The first describes the settings and the state, the second uses them. Look at how each of the three fields is protected, and why the first one is not protected at all.</p>
[[state]]
<p>The two visits gave the numbers 1 and 2, and after the loans came number 3. So the counter is really shared. It is an <code>AtomicU64</code>, a number that the processor can raise in one step that nobody can interrupt. For a plain count this is all you need.</p>
<p>The rules page asked for <code>State&lt;Arc&lt;Config&gt;&gt;</code>, although the router holds an <code>AppState</code>. The small block <code>impl FromRef</code> makes this possible. It says how to get the one part from the whole. A handler that only needs the settings shows this in its signature, and it can be tested with settings alone.</p>
<p>Then twenty people wanted book 1 at the same moment, and there were 3 copies. Exactly 3 got it, and 17 got 409. This is the work of <code>RwLock</code>. The name says how it behaves: many readers at once, or a single writer. With <code>write()</code> the handler gets the map for itself. It looks at the number and changes it, and only when the guard goes out of scope can the next one come in. If looking and changing were two separate steps, two people could both see the last copy.</p>
<h3>Settings are read once, at the start</h3>
<p>The name of the library and the number of days do not stand in the code. They come from <b>environment variables</b>, small named texts that the system hands to a program when it starts. So the same program can run on your laptop and on the server with different values, and a password never has to be in the source code.</p>
<p>Read them all in the first second and stop if one is bad. Here the program is started with a word where a number belongs.</p>
[[bad]]
<p>It says which setting is wrong, and what it found, and ends with a code that the deployment tool understands as failure. The old version keeps running and no customer notices. The alternative is a program that starts happily and reads <code>MAX_DAYS</code> in the handler for loans. Then the error appears on the first loan, perhaps at three in the morning.</p>
<h3>Under the surface: locks and await</h3>
<p>The lock in this program comes from the standard library. When it is taken, the next thread that wants it stops and waits, really stops. This is fine for the short moment in which a number is changed. It is not fine across an <code>.await</code>. There the handler may rest for 50 milliseconds until the database answers, and all others stand in front of the drawer for that time. In bad cases the thread that should finish the first handler is itself waiting for the lock, and nothing moves any more.</p>
<p>So the rule is: lock, copy or change, unlock, and only then await. The compiler helps, since a guard of the standard lock may not travel between threads and an Axum handler with such a guard across an await does not compile. Tokio has a <code>Mutex</code> of its own that may be held across an await. It is slower, and wishing for it is often a sign that the data belongs into a database.</p>
[[table]]
<p>That brings us to the limit of all this. The state lives in the memory of one process. If you restart the program, the shelf is full again. If you run two copies of the program behind a load balancer, each has its own shelf, and together they lend the last book twice. A lock protects against other threads and never against other processes. Use the state for settings, for connection pools and for counters. Things that matter go into the database, which is the next chapter.</p>
<p>Keep three things from this lesson: put handles into the state and not the data itself, read settings once and stop early, and never hold a lock while you wait for something slow.</p>
''', viz=viz('axvstate'),
 state=serve('state', {'src/state.rs': STATE_CFG, 'src/main.rs': STATE_MAIN}, [{'path': '/'}, {'path': '/'}, {'path': '/rules', 'note': 'This handler asked only for the settings.'}, {'m': 'POST', 'path': '/books/2/loans', 'note': 'The only copy of book 2.'}, {'m': 'POST', 'path': '/books/2/loans'}, {'burst': 20, 'm': 'POST', 'path': '/books/1/loans', 'time': False, 'note': 'Book 1 has 3 copies.'}, {'path': '/'}],
   env={'LIBRARY_NAME': 'City Library', 'MAX_DAYS': '21'},
   notes={'src/state.rs': {'pub fn from_env()': 'All settings in one place. A bad one gives a text that names it.', '#[derive(Clone)]': 'Axum clones the state for every request.', 'pub config: Arc<Config>': 'Never changes, so it needs no lock.', 'pub visits: Arc<AtomicU64>': 'One number, raised in a single step.', 'pub shelf: Arc<RwLock': 'Read, decide, change. This needs a lock.', 'impl FromRef<AppState>': 'Lets a handler ask for the settings alone.'},
          'src/main.rs': {'fetch_add(1': 'Returns the old number, so we add 1 for the text.', 's.shelf.write().unwrap()': 'Fails only if another thread panicked while it held the lock.', 'std::process::exit(1)': 'A code other than 0 means failure.', '.with_state(state)': 'From here on the handlers can ask for it.'}},
   title='Settings, a counter and a shelf'),
 bad=prog('badcfg', {'src/state.rs': STATE_CFG, 'src/main.rs': STATE_MAIN}, ['MAX_DAYS=soon LIBRARY_NAME=City cargo run -q'], want_error=True, only=[], title='The same program with a bad setting'),
 table=table(['What you share', 'Type in the state', 'Because'], [
    ['Settings', '<code>Arc&lt;Config&gt;</code>', 'nobody changes them'],
    ['A counter', '<code>Arc&lt;AtomicU64&gt;</code>', 'one step, no lock'],
    ['A small table that changes', '<code>Arc&lt;RwLock&lt;HashMap&gt;&gt;</code>', 'look and change must be one step'],
    ['A database pool', '<code>PgPool</code>', 'it is a counted pointer inside already'],
    ['Things of a single request', 'not the state at all', 'use an extractor or a local variable']])),
 kw=['State', 'AppState', 'with_state', 'Arc', 'clone', 'FromRef', 'AtomicU64', 'RwLock', 'Mutex across await', 'environment variables', 'config', 'fail fast'])

K.lesson('errors', 'Answer mistakes politely, and keep the details at home', fill('''
<p>A visitor asks for a book that is lent. A good librarian says: all copies of Dune are out, try again next week. A bad one says error. A third one says that the shelf on floor two, compartment 14, reports an inconsistency in card index B, and that the key hangs behind the door. The second answer helps nobody. The third is worse, since it helps only the wrong people.</p>
<p>A service gives answers of this kind all day. Most of them are no accident. A book that does not exist, a form without a number of days and a last copy that is gone are normal results of normal days. The visitor can do something about each of them, if he learns which one it was. And then there are the days when our own card index is broken. That is not his business, he can only come back later. We must learn all the details, and he must learn none. The picture has only one weak spot: programs read our answers as well as people, so the shape of an answer matters as much as its words.</p>
<h3>Three ways to do it badly</h3>
<p>The first way is to build a response at every place where something goes wrong. After a month there are fifty such places. Some answer with text, some with JSON, one says <code>"err"</code> and another <code>"error"</code>. Whoever writes the app for the phone needs fifty special cases.</p>
<p>The second way is to pass the text of the inner error to the client. It is convenient while you develop. In production it tells strangers the names of your tables, the paths on your disk and the versions of your libraries.</p>
<p>The third way is <code>unwrap()</code>. It takes the value out of a <code>Result</code> and <b>panics</b> if there is an error instead. A panic stops the current task. In a small tool this is acceptable. In a handler it means that the visitor gets no answer.</p>
[[viz]]
<p>Try the broken file with both ways. With the question mark the error walked out of the handler, was turned into a status, and the details went into the log. With <code>unwrap</code> the task was dead at that line, and the client was left with a closed connection.</p>
<h3>One type for everything that can go wrong</h3>
<p>In Rust a function that can fail returns a <code>Result</code>. The question mark behind a call means: if this is an error, leave the function now and return it. So we need one error type that all handlers can return, and one place that knows how to make a response of it. The type is an enum, a list of named cases. The place is <code>IntoResponse</code>, the trait for everything that Axum can send.</p>
[[errors]]
<p>Start with the good loan. Asha takes the last copy of Dune for 14 days and gets 201, which means created. The same request again gets 409, conflict. Nothing is wrong with the request itself, but the state of the world does not allow it. Then she asks for 400 days. The JSON fits the struct, the number is just not sensible, so the handler itself says no with <code>AppError::Invalid</code>. The client sees 422.</p>
<p>The next two answers would have been plain text in the last lessons, because Axum wrote them. Now they have our shape. The trick is <code>AppJson</code>, four lines at the end of the first file. It behaves like <code>Json</code>, and when that says no, the rejection is changed into an <code>AppError</code> by the <code>From</code> block. The status stays what Axum chose, 422 for the missing field. The body with 2,000 letters was stopped at 1,024 bytes by <code>DefaultBodyLimit</code>, before any parsing, with 413.</p>
<p>Now compare the two sides of <code>/visitors</code>. The client reads that something went wrong on our side. The log has the reason: the counter file is broken, invalid digit found in string. The question mark in that handler worked with an error of the standard library, because we wrote a <code>From</code> for it as well. This is how the type grows: for each foreign error one small block that decides which case it is.</p>
<p>The last request shows a gap that I left on purpose. <code>/books/two</code> still answers in plain text, since <code>Path</code> has its own rejection and we only changed the one of <code>Json</code>. An assignment at the end of the chapter closes it.</p>
[[table]]
<h3>What a panic really does</h3>
<p>The next program calls <code>unwrap</code> on an error, once bare and once below a layer that catches panics.</p>
[[panicrun]]
<p>For the bare route curl reports an empty reply. No status, no body, nothing that a client could show. The log has the line of the panic, but only because the standard library writes it there. The second route has the same mistake. Here <code>CatchPanicLayer</code> stood between the handler and the connection. It caught the panic and answered 500. The third request proves that the program itself is still alive. Tokio runs each connection in its own task, so a panic ends one of them and not the process.</p>
<p>That sounds comforting, and it leads to a dangerous belief: panics in Rust services are harmless. They are not. If the panicking task held a standard lock, that lock is <b>poisoned</b>, and each later <code>.unwrap()</code> on it panics too. In a program that is set to abort on panic, everything stops. And when the broken input comes with every request, one small unwrap takes down the whole service. This happened at a size that the whole world noticed.</p>
[[story]]
<h3>So where may unwrap stand?</h3>
<p>In tests, where a panic is exactly the red light you want. In <code>main</code> before the port is opened, where stopping is right. And in the rare place where you can prove that it cannot fail, for example for a text that is written in the code itself. There write <code>expect</code> with the proof as its text. In a handler and in everything it calls, use the question mark. You can let the compiler watch over it with the Clippy rule <code>unwrap_used</code>.</p>
<p>The price of the one error type is that it knows all parts of the program. In a large service it gets long, and some teams then use one type per area. There is also a standard format for such JSON bodies, RFC 9457, named problem details, with fields like type, title and status. If other companies use your API, take that format. The structure of the code stays the same, only the <code>json!</code> line changes.</p>
<p>To remember: errors that the client can fix get a clear status, a code for programs and a sentence for people. Errors that are ours get 500 and one harmless sentence, and the rest goes into the log.</p>
''', viz=viz('axverr'),
 errors=serve('errors', {'src/error.rs': ERROR_RS, 'src/main.rs': ERROR_MAIN}, [
  {'path': '/books/2'}, {'path': '/books/9'}, {'m': 'POST', 'path': '/books/2/loans', 'json': LOAN, 'note': 'The last copy.'}, {'m': 'POST', 'path': '/books/2/loans', 'json': LOAN, 'note': 'And once more.'},
  {'m': 'POST', 'path': '/books/2/loans', 'json': {'member': 'asha', 'days': 400}}, {'m': 'POST', 'path': '/books/2/loans', 'json': {'member': 'asha'}},
  {'m': 'POST', 'path': '/books/2/loans', 'json': {'member': 'a' * 2000, 'days': 14}, 'note': 'big.json has a name of 2,000 letters.'}, {'path': '/visitors', 'note': 'Our own data is broken.'}, {'path': '/nothing'}, {'path': '/books/two'}],
  notes={'src/error.rs': {'pub enum AppError': 'Every case has a name. The compiler complains if one is forgotten below.', 'AppError::Internal(detail) =>': 'The details go to the log, the client gets a fixed sentence.', 'impl From<JsonRejection>': 'Keeps the status that axum chose and gives it our shape.', '#[from_request(via(Json), rejection(AppError))]': 'Read the body with Json, answer with AppError.'},
         'src/main.rs': {'ok_or(AppError::NotFound("book"))?': 'None becomes an error, and the question mark returns it.', '(1..=28).contains': 'A rule of the house. The type cannot know it.', '"12x".parse()?': 'The question mark uses our From block for ParseIntError.', '.fallback(': 'Answers every address that no route knows.', 'DefaultBodyLimit::max(1024)': '1,024 bytes are plenty for a loan.'}},
  title='One error type for the whole library'),
 table=table(['Status', 'In the library', 'Who has to act'], [
    ['404 Not Found', 'there is no book 9', 'the client'],
    ['409 Conflict', 'all copies are lent', 'the client, later'],
    ['413 Payload Too Large', 'the form has 2,000 letters', 'the client'],
    ['422 Unprocessable Entity', '400 days, or a missing field', 'the client'],
    ['500 Internal Server Error', 'our file is broken', 'we do, and quickly']]),
 panicrun=serve('panic', {'src/main.rs': PANIC}, [{'path': '/bare'}, {'path': '/caught'}, {'path': '/health', 'note': 'Is the program still alive?'}],
   sub=[(r" \(\d+\) panicked", ' panicked')], notes={'src/main.rs': {'copies.unwrap()': 'The value is an error, so this line panics.', 'CatchPanicLayer::new()': 'Turns a panic into a 500. It covers the routes that were added before it.'}}, title='The same mistake, bare and caught'),
 story=story('One unwrap and a large part of the web', '18 November 2025, Cloudflare', '<p>At 11:20 UTC many websites behind Cloudflare began to answer with errors. A change of database permissions had made a query return rows twice, so a file with features for the bot detection became about twice as long as usual. The program that read it had room for 200 features and normally used about 60. The file was over that limit, the check returned an error, and the code called unwrap on it. The log of the Rust program said: thread fl2_worker_thread panicked: called Result::unwrap() on an Err value. The main trouble lasted until 14:30 UTC, and everything was normal again at 17:06.</p><p>The limit itself was reasonable. What was missing was a plan for the day when it is reached, for example to keep the old file and to raise an alarm.</p>', 'https://blog.cloudflare.com/18-november-2025-outage/')),
 kw=['IntoResponse', 'AppError', 'Result', 'question mark', 'From', 'JsonRejection', 'AppJson', 'DefaultBodyLimit', 'fallback', 'unwrap', 'panic', 'CatchPanicLayer', 'lock poisoning', 'Cloudflare', 'RFC 9457', '409', '500'])

K.lesson('layers', 'Layers do the same thing for every request', fill('''
<p>Behind the entrance of the library stands a man with a stamp. Every visitor gets a number on the hand. A few steps further a woman writes down the time at which each number comes in, and later the time at which it goes out. At the reading room hangs a clock: after one hour somebody comes and says kindly that the seat is needed. None of these people knows anything about books. And no librarian has to think of stamps, times or seats.</p>
<p>In a service these people are called <b>layers</b>, or middleware. A layer stands between the network and your handlers. It sees every request on its way in and every response on its way out. The library example is honest about the main point: each does one small thing for everybody. It hides one detail. In the building the stations stand in a row, while in the program each layer wraps around the next, like the skins of an onion. The way out leads through the same skins in reverse.</p>
<h3>What it would look like without them</h3>
<p>Say you want a log line with the duration of every request. In each handler you would remember the time at the start and write the line at the end. But handlers have several ends, one for each question mark. So the failed requests, the ones that you care about most, would have no line. For a time limit it is worse still. A handler that hangs cannot interrupt itself.</p>
<p>A layer solves both, because it stands outside. It starts the clock, calls everything inside it and waits. Whatever happens in there, it comes back to the layer. And since the handler is an async function, the layer can stop waiting at any moment and throw it away.</p>
[[viz]]
<p>In the picture watch the third choice, where the trace stands inside the limit. The slow request is cut off, and the trace is cut off with it. The client got its 504, and the log stayed empty. The order is not a matter of taste.</p>
<h3>Five layers around two handlers</h3>
<p>The program uses four layers of the crate <code>tower-http</code> and one of our own. A <b>request id</b> is a number for one request, which appears in the answer and in each log line. <b>Tracing</b> writes the log lines and opens a <b>span</b> for each request, a kind of bracket. Every line inside it carries the values of the bracket. The handler for the report sleeps for five seconds, which plays a database that does not answer.</p>
[[layersrun]]
<p>Read the log of the first request from top to bottom. Our layer on the way in, the handler, our layer on the way out, then the line of the trace. That is the onion in four lines. The id came from the client, since it had sent <code>desk-42</code>, and the layer keeps an id that is already there. It stands in front of all four lines, although the handler only wrote that it works. The span added it.</p>
<p>The report took 1,000 ms and not 5,000. The answer is 504 and its id is a long random one, because this client had sent none. Look for the line of our layer on the way out. It is missing. When the limit struck, it dropped everything inside, and our layer was inside. In Rust a dropped async function simply never continues. There is no exception and no last word. If a customer calls and reads this id to you, you find these lines in a second.</p>
<h3>What a browser asks before it asks</h3>
<p>The third request has the method OPTIONS. Browsers send it by themselves when a web page of one site wants to send data to another site. It is called a <b>preflight</b>, and it asks: may a page from <code>https://library.example</code> send a POST to you? The set of rules is called <b>CORS</b>. Our layer answered with the allowed origin and methods, and the handler was never bothered.</p>
<p>The last request came from <code>https://evil.example</code>, and it got the books with status 200. This surprises nearly everybody. CORS does not keep anyone out. The header in the answer says which site is allowed, and it is the browser that compares and then hides the answer from the page. curl does not care, and neither does an attacker with a script. If data is not for everybody, it needs a login. CORS only makes sure that the browser of your members is not used against them by another site.</p>
<h3>Where to put which layer</h3>
<p><code>ServiceBuilder</code> lists the layers from the outside to the inside, so you read them in the order in which a request meets them. If you call <code>.layer()</code> several times on a router instead, the last call is the outermost, exactly the other way round. Mixing both styles is a good way to confuse yourself, so choose the first.</p>
[[table]]
<p>A layer on a router covers only the routes that were added above it. You saw this with the panic layer in the last lesson. It is useful, for example for a limit of 30 seconds on the one slow report. And it is a trap, since a route that is added at the bottom of the file next month gets no layer, and nobody is warned. Put all routes first and the layers last.</p>
<h3>How a layer works inside</h3>
<p>Below it all is one trait of the crate <code>tower</code>, called <code>Service</code>. A service is anything that takes a request and returns a response later. A handler is one. A router is one. A layer is a function that takes a service and gives back a bigger one with the old one inside. So the whole stack is a single value, made once at the start. With <code>middleware::from_fn</code> you write such a layer as a normal async function, and <code>next.run(req).await</code> is the place where the inside happens. For most needs this is enough.</p>
<p>The time limit deserves a second look. It ends our handler, and not the work in other places. If the handler had asked a database, that query may still be running there. A limit in the database and a limit for each call to other services belong to it. The number itself is a choice. One second is right for a page of books and wrong for an upload. Take what your slowest honest request needs, and add some room.</p>
[[sre]]
<p>Each layer costs a little time, usually a few microseconds, and one more thing to know. What costs more is a layer that does too much. If it asks the database for every request, the health check does so as well. Rules that concern one handler do not belong here, they belong into an extractor.</p>
<p>The short version: things that hold for all requests go into layers. The first in the list is the outermost. Request id and trace go outside, then the time limit, and every service needs one.</p>
''', viz=viz('axvonion'),
 layersrun=serve('layers', {'src/main.rs': LAYERS}, [
  {'path': '/books', 'h': {'x-request-id': 'desk-42'}, 'note': 'The client brings its own number.'}, {'path': '/report', 'note': 'This handler would need 5 seconds.'},
  {'m': 'OPTIONS', 'path': '/books', 'h': {'origin': 'https://library.example', 'access-control-request-method': 'POST'}, 'note': 'What a browser sends before a POST from another site.'},
  {'path': '/books', 'h': {'origin': 'https://evil.example'}, 'show': ['x-request-id', 'access-control-allow-origin'], 'note': 'A page of a strange site asks.'}],
  sub=[('f4a9c6dd', 'f4a9c6dd')],
  notes={'src/main.rs': {'async fn announce': 'A layer of our own, written as a function.', 'next.run(req).await': 'Everything further inside happens here.', 'from_secs(5)': 'Plays a database that does not answer.', 'ServiceBuilder::new()': 'Read the list from top to bottom: that is the way in.', 'SetRequestIdLayer::new': 'Gives each request a number, unless it has one.', 'info_span!("request"': 'All log lines inside this span carry the id, the method and the path.', 'PropagateRequestIdLayer': 'Copies the number onto the response.', 'TimeoutLayer::with_status_code': 'After one second it drops what is inside and answers 504.', 'allow_origin(shop)': 'One exact address. Any would allow every site.', '.layer(layers)': 'Last, so that all routes above are covered.'}},
  title='Five layers around two handlers'),
 table=table(['From outside to inside', 'Why here'], [
    ['Request id', 'everything further in can use the number'],
    ['Trace', 'must see the final status, also that of the time limit'],
    ['Time limit', 'covers all the work, and nothing that has to report about it'],
    ['CORS', 'answers preflights before any real work'],
    ['Login, limits for each user', 'close to the handlers, chapter 3 shows them']]),
 sre=note('The book on site reliability by Google has a chapter on <a href="https://sre.google/sre-book/addressing-cascading-failures/" target="_blank" rel="noopener">cascading failures</a>. It advises to set a deadline for every request, since work without one can hold on to memory and threads until the program is restarted. In the System Design subject the chapter on resilience follows this idea further, if you want to read on.', 'tip')),
 kw=['layer', 'middleware', 'tower', 'ServiceBuilder', 'onion', 'request id', 'TraceLayer', 'span', 'tracing', 'TimeoutLayer', '504', 'CORS', 'preflight', 'CorsLayer', 'from_fn', 'Service trait', 'layer order'])

K.lesson('block', 'A handler must not sit on its thread', fill('''
<p>A kitchen has two cooks and thirty orders. It works because a cook puts the soup on the stove and turns to the salad while it heats. Now one of them has the habit of standing beside the pot with a spoon until it boils. He is not lazy, he is watching. But for these twenty minutes the kitchen has one cook. If both have the habit, thirty guests wait and nobody is really working.</p>
<p>The cooks are the <b>worker threads</b> of Tokio. By default there are as many as the machine has processor cores. The orders are requests, and there may be thousands. The stove is everything that takes time without needing you: a database, another service, a timer. The picture breaks at one point. A real cook who is called would walk away from the pot. A thread cannot be called. Tokio waits until the task gives the thread back on its own.</p>
<h3>When a task gives the thread back</h3>
<p>It does so at an <code>.await</code>, and only there. When the thing behind the await is not ready, the function is put aside with all its variables, and the thread takes the next task. As soon as the answer arrives, the function continues where it stopped, perhaps on another thread. Between two awaits nobody can interrupt it. This is called <b>cooperative</b> scheduling, because it relies on everybody being fair.</p>
<p>So a handler is unfair if it needs long between two awaits. That happens in two ways. Either it calculates for a long time, for example it hashes a password, shrinks a photo or parses a huge file. Or it calls something that waits in the old way, such as <code>std::thread::sleep</code>, <code>std::fs::read</code> or a database library without async. The compiler gives no warning. The function looks like any other.</p>
[[viz]]
<p>Eight requests on two threads needed four rounds. The last visitor waited 1,200 ms for work that takes 300. With an await all eight waited at the same time, and the threads were free.</p>
<h3>The measurement</h3>
<p>The program has the same three handlers. It is allowed only two worker threads, so that the effect is easy to see. The first group of three runs sends eight requests at once. After that come two blocking requests in the background, and then the tiny health check, which only returns the word ok.</p>
[[blockrun]]
<p>The numbers match the picture. The waiting handler: all eight after 300 ms. The blocking one: the first after 300 and the last after 1,200 ms, which is 8 / 2 × 300. Moved to other threads: 300 ms again.</p>
<p>The last answer is the one that hurts in real life. The health check does nothing, and it took about 250 ms, because both cooks were standing at their pots. Imagine a report that keeps the threads for ten seconds. Then the system that watches your service asks for its health, gets no answer, and concludes that the program is dead. It restarts it. Now all the other requests are lost as well. A slow report has become an outage, and the log of the report shows nothing unusual.</p>
<h3>Two ways out</h3>
<p>For waiting, use the async version: <code>tokio::time::sleep</code>, <code>tokio::fs</code>, sqlx for databases, reqwest for calls. For real work use <code>spawn_blocking</code>. It sends the function to a second group of threads, made for exactly this, and gives you something to await. Tokio starts such threads when they are needed, at most 512 by default.</p>
<p>512 threads do not make 512 processors. If each function calculates at full speed on a machine with four cores, more than four at once only make each other slower. For such work put a gate in front, a <code>Semaphore</code> that lets in as many as you have cores. In the auth chapter we do this for password hashing. For work that takes minutes neither way is right. That belongs into a job queue, and the last chapter builds one.</p>
[[table]]
<h3>How long is too long</h3>
<p>A rule of thumb among Tokio users is that a task should reach an await within 10 to 100 microseconds. Building a small JSON answer is far below that. Checking a password with Argon2 takes tens of milliseconds, a thousand times too long. Between these two you have to measure. Take the release build for that, since a debug build is several times slower and will accuse the innocent.</p>
<p>How do you notice it in production? The typical sign is that all routes get slow at the same moment, also those that have nothing to do with each other, while the processor is either full or strangely quiet. If the processor is full, somebody calculates. If it is quiet, somebody waits in the old way. A database problem looks different, there only the routes with queries are slow.</p>
<h3>Async does not make anything faster</h3>
<p>Many people learn async in the hope of speed. One request alone is not a microsecond faster with it. In our first run a single visitor would have waited 300 ms in all three cases. What async buys is that a waiting request costs almost nothing. With one thread per request, ten thousand waiting visitors need ten thousand threads, each with its own stack. As tasks they need a few kilobytes each.</p>
<p>From this follows when you can do without: a small tool that does one thing after the other has no use for async. And a service with much calculating and few visitors gains little. The library is the other kind. It mostly waits for its database, and that is where async is at home.</p>
<p>Remember the two cooks. An await gives the thread back, everything else keeps it. Move long work to <code>spawn_blocking</code>, and be suspicious when all routes get slow together.</p>
''', viz=viz('axvblock'),
 blockrun=serve('block', {'src/main.rs': BLOCK}, [{'burst': 8, 'path': '/waiting'}, {'burst': 8, 'path': '/blocking'}, {'burst': 8, 'path': '/moved'},
  {'bg': 'a', 'path': '/blocking', 'wait': 0}, {'bg': 'b', 'path': '/blocking', 'wait': 0.05}, {'path': '/health', 'time': True, 'note': 'A tiny request that needs no work at all.'}],
  notes={'src/main.rs': {'std::thread::sleep': 'Stands for work that keeps the processor busy, or for an old library.', 'tokio::time::sleep': 'Gives the thread back until the time is over.', 'spawn_blocking(make_pdf)': 'Runs on another thread. This handler only waits for the result.', 'worker_threads = 2': 'Few threads make the effect visible. Without this you get one per core.'}},
  title='Eight requests, two threads, three habits'),
 table=table(['The handler wants to', 'Write'], [
    ['wait for time, network or a database', 'the async version, then <code>.await</code>'],
    ['read a small file', '<code>tokio::fs</code>, which uses the blocking threads for you'],
    ['calculate for more than a millisecond', '<code>spawn_blocking</code>, with a semaphore in front'],
    ['do work of minutes', 'a job queue, chapter 5']])),
 kw=['blocking', 'worker threads', 'await', 'cooperative scheduling', 'spawn_blocking', 'std::thread::sleep', 'tokio::time::sleep', 'Semaphore', 'health check timeout', 'async performance'])

SOLP = '<p>The derive needs three things: the extractor to use, the error to answer with, and a From that turns one into the other.</p>' + serve('apppath', {'src/main.rs': APPPATH}, [{'path': '/books/2'}, {'path': '/books/two'}], notes={'src/main.rs': {'#[derive(FromRequestParts)]': 'Parts, because a path is in the head.', 'impl From<PathRejection>': 'Keeps the status of axum.'}}, title='AppPath: also this error has our shape')

K.lesson('levels', 'Practice: from one route to a steady service', f'''
<p>The ladder tells the chapter at four depths. After it comes a lab in which you put all pieces into one program. The Assignments tab has three smaller tasks that run in the browser on the Rust Playground, with tests.</p>
{ladder('<p>A handler gets its input from extractors and returns a value. If the input is wrong, Axum answers and your code does not run.</p>',
        '<p>Head extractors first, the body last. Handles in the state, settings read once. One error enum with IntoResponse, and the question mark everywhere.</p>',
        '<p>Request id, trace and time limit as layers, in that order from outside. Own extractors for rules that repeat. No blocking between two awaits.</p>',
        '<p>Write a tower Service by hand, pass deadlines on to the calls you make, protect expensive work with a semaphore, and watch how late tasks get their turn in production.</p>')}
{grow('Routes and extractors.', 'State, one error type, layers.', 'Deadlines, blocking work and overload.')}
{lab('the whole library in memory', '<ol><li>Make a project with <code>cargo new library</code> and copy the Cargo.toml of the first lesson into it.</li><li>Take <code>state.rs</code> and <code>error.rs</code> from the projects of this chapter. Put a <code>Book</code> with a title into the shelf, instead of the bare number.</li><li>Write three routes: list with <code>Page</code>, one book, lend one copy. All errors go through <code>AppError</code>.</li><li>Add the layers. Send a request that takes too long and find it in the log by its id.</li><li>Send 50 loans at once for a book with 3 copies: <code>seq 50 | xargs -P 50 -I{} curl -s -o /dev/null -w "%{{http_code}}\\n" --json @loan.json localhost:3000/books/1/loans | sort | uniq -c</code>. You must see 3 times 201.</li><li>Stop the program and start it again. All loans are gone. That is the reason for the next chapter.</li></ol>')}
<h3>Two larger assignments</h3>
<p><b>Medium.</b> In the lesson on errors <code>/books/two</code> still answered in plain text. Write <code>AppPath</code> in the same way as <code>AppJson</code>, so that this error gets the JSON shape too. The hint is in the names: the rejection is called <code>PathRejection</code>, and for a head extractor you derive <code>FromRequestParts</code>. A solution that ran is below.</p>
<p><b>Hard.</b> Write a layer with <code>from_fn</code> that lets at most 10 requests through at the same time and answers 503 to the rest at once. Use <code>tokio::sync::Semaphore</code> and <code>try_acquire</code>. Send 30 requests to a slow route and count the answers.</p>
<details class="ax-sol"><summary>Show the solution for AppPath</summary>{SOLP}</details>
''', kw=['beginner', 'expert', 'lab', 'assignments', 'AppPath', 'PathRejection'])

K.lesson('recap', 'Chapter summary', f'''
<p>The library can now deal with strangers. It reads their requests with types, shares its settings without global variables, and answers mistakes in one shape. Layers give every request a number, a log line and a time limit, and no handler blocks the others. What it cannot do yet is remember. After a restart every loan is forgotten.</p>
{recap([
    '<b>Extractors</b> run in the order of the arguments. The first one that says no answers for all: 400, 413, 415 or 422.',
    '<b>The body</b> can be read once, so its extractor comes last. <code>#[debug_handler]</code> explains the long error message.',
    '<b>State</b> is cloned for each request. Put <code>Arc</code> handles into it, read settings once and stop early.',
    '<b>One error enum</b> with <code>IntoResponse</code>. Clear answers for the client, details only in the log, no unwrap in handlers.',
    '<b>Layers</b>: the first in the list is outermost. Request id, trace, time limit, CORS. CORS is not a login.',
    '<b>Await</b> gives the thread back. Long work goes to <code>spawn_blocking</code>.'],
    'The same library on a real PostgreSQL database, with queries that the compiler checks.')}
{files('Three tasks without crates: choose the status for a bad body, write down the way through the layers, and calculate a safe page.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does an extractor do?', ['It takes one part of the request and turns it into a typed value', 'It sends the response', 'It opens the network port', 'It stores the request in the database'], 0, 'The librarian reads the slip.', 'You write the type into the arguments and axum fills it before the handler starts. Sending the response is the job of the return value, and the port belongs to main.')
K.quiz('e', 'A request to /books/two reaches the route /books/{id} with Path<u32>. What happens?', ['axum answers 400 and the handler does not run', 'The handler runs with id 0', 'The program panics', 'axum answers 404'], 0, 'Who writes a rejection?', 'The word two is no number, so Path says no with 400. A 404 would mean that no route fits, but the address does fit the pattern. There is no silent default value.')
K.quiz('e', 'What belongs into the state?', ['Things that many requests share, such as settings', 'The body of the current request', 'The answer of the last request', 'The name of the current user'], 0, 'Longer than one request.', 'The state is shared by everybody at the same time. If you put data of one person there, the next request may read it. Such data comes from an extractor.')
K.quiz('e', 'Which status fits when the last copy is already lent?', ['409 Conflict', '400 Bad Request', '404 Not Found', '500 Internal Server Error'], 0, 'The request is fine, the world says no.', 'The form was right and the book exists, so 400 and 404 would send the client looking in the wrong place. 500 would mean that we made a mistake.')
K.quiz('m', 'curl -d sends proper JSON and the server says 415. What is missing?', ['The header content-type: application/json', 'A field in the body', 'A closing brace', 'A login'], 0, 'The label on the envelope.', 'Json looks at the label before the content, and -d labels the body as a form. A missing field gives 422, a missing brace gives 400. The option --json sets the header for you.')
K.quiz('m', 'Why must Json be the last argument?', ['It uses up the body, and the body can be read only once', 'JSON is slower than the other parts', 'The arguments are sorted by name', 'So that the state is created first'], 0, 'A letter written on ice.', 'The body arrives from the network in pieces and is handed out once. The head is already in memory and can be read by all. Speed is not the reason, although it is a nice effect that bad paths are refused first.')
K.quiz('m', 'A handler uses unwrap and the value is an error. What does the client see without a catch panic layer?', ['A closed connection without any status', 'Status 500 with the error text', 'Status 400', 'Nothing changes, axum tries again'], 0, 'Look at the bare route.', 'The task of the connection ends in the panic, so nobody is left to write a response. Many expect a 500, but that needs CatchPanicLayer, or better a question mark.')
K.quiz('m', 'The trace layer stands inside the time limit. What is missing for a request that is too slow?', ['Its log line', 'Its answer', 'Its request id in the response', 'Nothing'], 0, 'What does the limit throw away?', 'The limit drops everything inside it, also the trace that wanted to write the line at the end. The client still gets 504, so the problem is only visible to you, as a hole in the log.')
K.quiz('h', 'A page of evil.example calls your API. CorsLayer allows only library.example. What happens?', ['The server answers, and the browser hides the answer from that page', 'The server answers 403', 'The connection is refused', 'The handler never runs'], 0, 'Who compares the two addresses?', 'You saw status 200 in the run. The rule is enforced by the browser and not by the server, so curl and scripts can ignore it. Data that is not public needs a login.')
K.quiz('h', 'All routes become slow at the same moment, also the health check. The database is fine. What do you look for?', ['A handler that works long without an await', 'A missing index', 'A wrong status code', 'Too many routes in the router'], 0, 'Two cooks at their pots.', 'When the worker threads are kept, even requests without any work must wait. A missing index would slow down only the routes that use that query.')
K.quiz('h', 'State holds a HashMap directly, not behind an Arc. A handler removes an entry. What do later requests see?', ['The entry is still there', 'The entry is gone', 'A compiler error in the handler', 'An empty map'], 0, 'What does clone copy here?', 'Each request gets its own copy of the map and throws it away at the end. The code compiles and runs, which makes this mistake hard to find. With an Arc the clone is only a pointer to one map.')
K.quiz('x', 'Interview: a handler holds a std Mutex guard and awaits a database call. What do you say?', ['It does not compile as a handler, and with an async lock it would make all others wait for the database', 'It is fine, since await releases the lock', 'It is fine as long as the call is fast', 'The Mutex should be put into an Arc'], 0, 'Lock, copy, unlock, await.', 'The guard may not move between threads, so the future cannot be a handler. An await gives back the thread and never the lock. Changing to the Mutex of Tokio makes it compile, but everybody then stands in line for each query.')
spread(K)

K.calc('e', '8 blocking requests of 300 ms arrive together at 2 worker threads. After how many ms is the last one done?', '1200', 'Count the rounds.', ['2 run at the same time, so 8 / 2 = 4 rounds.', 'Each round takes 300 ms.', eq('4 × 300 = 1200 ms')], check=1200)
K.calc('e', 'A client asks for page 5 with 20 rows. Which OFFSET goes to the database?', '80', 'Full pages before it.', ['4 pages come before page 5.', 'Each has 20 rows.', eq('(5 − 1) × 20 = 80')], check=80)
K.calc('m', 'A book has 3 copies. 20 people ask at once and the lock works. How many get 409?', '17', 'Who gets none?', ['3 people get a copy.', 'All others are refused.', eq('20 − 3 = 17')], check=17)
K.calc('m', 'The handler needs 2,500 ms, the time limit is 1,000 ms. After how many ms does the client have an answer?', '1000', 'The limit answers.', ['2,500 is more than 1,000.', 'The limit drops the handler and writes 504 itself.', eq('1000 ms')], check=1000)
K.calc('h', 'A service has 4 worker threads. A blocking handler takes 50 ms. How many such requests per second can it answer at most?', '80', 'One thread first.', ['One thread manages 1000 / 50 = 20 in a second.', 'There are 4 threads.', eq('4 × 20 = 80')], check=80)
K.calc('h', 'With await instead, each request waits 50 ms for the database, and 200 requests may wait at the same time. How many per second?', '4000', 'Requests in flight, divided by the time of one.', ['Each place is used 1000 / 50 = 20 times in a second.', '200 places.', eq('200 × 20 = 4000')], check=4000)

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
''', 'map, push, then the same map on a reversed iterator.', '<p>This is the order in which the log lines of the layers example came out.</p>')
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

K.must('Extractors', 'Path, Query, HeaderMap, State read the head. One of Json, String, Form reads the body and stands last. The first refusal answers.')
K.must('Own extractor', 'impl FromRequestParts for a type, call a ready made extractor inside, add the rule. Then no handler can forget it.')
K.must('State', 'A Clone struct of Arc handles, with_state, FromRef for one part. Settings from the environment once, exit on a bad one.')
K.must('Errors', 'One enum with IntoResponse. From for foreign errors, ? in handlers, details into tracing::error!, a harmless 500 for the client.')
K.must('Layers', 'ServiceBuilder: outermost first. SetRequestId, TraceLayer, PropagateRequestId, TimeoutLayer::with_status_code, CorsLayer. Routes first, layers last.')
K.must('Blocking', 'Only await gives the thread back. spawn_blocking for heavy work, async libraries for waiting.')

T = K.topic(
    slug='rs-axum-app', topic='rs-axum-app', step=(1, 'Build the service', 'rs-ax1', 'One library service: requests, a real database and logins.', 'Advanced'),
    title='A production Axum app: extractors, state, errors and layers', short='Axum app', badge='A.1', minutes=95,
    lead='Start one library service that grows through this whole part. It reads requests with extractors, shares settings without globals, answers every mistake in one shape, gives each request a number and a time limit, and never blocks its own threads. Every answer on this page comes from the running program.',
    desc='Axum 0.8.9 in production: extractors Path Query Json HeaderMap, FromRequestParts, custom extractor, rejections 400 413 415 422, debug_handler, State, FromRef, Arc, config from environment, IntoResponse AppError, JsonRejection, unwrap and panic, CatchPanicLayer, tower ServiceBuilder, TraceLayer, request id, TimeoutLayer, CorsLayer, blocking and spawn_blocking',
    summary='Extractors, shared state, one error type, layers and blocking work, on a running service.',
    keywords=['axum', 'extractors', 'IntoResponse', 'tower', 'TraceLayer', 'CORS', 'spawn_blocking'],
    recap='<p>Types read the request, handles share the state, one enum answers every mistake, and layers watch over all requests. Only an await gives the thread back.</p>',
    added='2026-12-25')
