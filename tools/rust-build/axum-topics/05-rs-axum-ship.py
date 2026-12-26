# Axum in production A.5: the server. Checked against axum 0.8.9 (with_graceful_shutdown, MatchedPath), tokio-util 0.7.20
# (CancellationToken, TaskTracker), tower 0.5.3 (LoadShedLayer, GlobalConcurrencyLimitLayer), metrics 0.25 with
# metrics-exporter-prometheus 0.19, opentelemetry 0.33 with tracing-opentelemetry 0.34, and the W3C traceparent header.
# Stories: SEC press release 2013-222 (Knight Capital) and the Slack engineering blog on 4 January 2021.
# The Dockerfile is shown and was not built here. Spans are printed, not sent to a collector. All other runs are real.
from cvkit import ladder, table, viz, eq
from coreaikit import recap
from pykit import grow
from rskit import RKit, chapter, files, show, lab
from axumkit import prog, serve, story, fill, spread, at, MANIFEST
from axumlib import ERR, FULL_LIB, LIB_MAIN, LIMIT, LOANS, MEMBER, MIG, PASSWORD, SESSION

chapter('rs-axum-ship')
K = RKit()

SERVE = '''
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await?;'''

CONFIG = '''
use std::{fmt, str::FromStr, time::Duration};

/// A text that must not be printed. Whoever needs it has to call open(), and that can be searched for.
pub struct Secret(String);

impl Secret {
    pub fn open(&self) -> &str {
        &self.0
    }
}

impl fmt::Debug for Secret {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str("***")
    }
}

#[derive(Debug)]
pub struct Config {
    pub database_url: Secret,
    pub port: u16,
    pub pool_size: u32,
    pub time_limit: Duration,
}

/// Reads one variable. Problems are collected, so that one start shows all of them.
fn read<T: FromStr>(name: &str, default: Option<T>, wrong: &mut Vec<String>) -> Option<T> {
    match (std::env::var(name), default) {
        (Ok(text), _) => match text.parse() {
            Ok(v) => Some(v),
            Err(_) => {
                wrong.push(format!("{name} is not readable")); // without the value, it may be a secret
                None
            }
        },
        (Err(_), Some(d)) => Some(d),
        (Err(_), None) => {
            wrong.push(format!("{name} is missing"));
            None
        }
    }
}

impl Config {
    pub fn from_env() -> Result<Config, Vec<String>> {
        let mut wrong = vec![];
        let url = read::<String>("DATABASE_URL", None, &mut wrong);
        let port = read("PORT", Some(3000), &mut wrong);
        let pool_size = read("POOL_SIZE", Some(10), &mut wrong);
        let seconds = read("TIME_LIMIT_SECONDS", Some(5), &mut wrong);
        if pool_size == Some(0) {
            wrong.push("POOL_SIZE must be at least 1".into());
        }
        match (url, port, pool_size, seconds) {
            (Some(url), Some(port), Some(pool_size), Some(s)) if wrong.is_empty() => {
                Ok(Config { database_url: Secret(url), port, pool_size, time_limit: Duration::from_secs(s) })
            }
            _ => Err(wrong),
        }
    }
}
'''
CONFIG_MAIN = '''
mod config;

fn main() {
    let config = config::Config::from_env().unwrap_or_else(|wrong| {
        eprintln!("The settings are wrong:");
        wrong.iter().for_each(|w| eprintln!("  {w}"));
        std::process::exit(1);
    });
    println!("{config:?}");
    println!("port {}, {} connections, limit {:?}", config.port, config.pool_size, config.time_limit);
    println!("the pool gets an address of {} letters", config.database_url.open().len());
}
'''

LOGS = '''
use std::time::{Duration, Instant};

use axum::{Router, extract::{MatchedPath, Path, Request}, http::StatusCode, middleware::{self, Next}, response::Response, routing::get};
use opentelemetry::{global, propagation::Extractor, trace::TracerProvider};
use opentelemetry_sdk::{error::OTelSdkResult, propagation::TraceContextPropagator, trace::{SdkTracerProvider, SpanData, SpanExporter}};
use tracing::{Instrument, info, info_span, warn};
use tracing_opentelemetry::OpenTelemetrySpanExt;
use tracing_subscriber::{EnvFilter, Layer, layer::SubscriberExt, util::SubscriberInitExt};

/// Prints finished spans. In production this place is taken by the OTLP exporter, which sends them to a collector.
#[derive(Debug)]
struct Print;

impl SpanExporter for Print {
    async fn export(&self, batch: Vec<SpanData>) -> OTelSdkResult {
        for s in batch {
            let ms = s.end_time.duration_since(s.start_time).unwrap_or_default().as_millis();
            println!("SPAN trace={} span={} parent={} {} {ms} ms", s.span_context.trace_id(), s.span_context.span_id(), s.parent_span_id, s.name);
        }
        Ok(())
    }
}

struct Headers<'a>(&'a axum::http::HeaderMap);

impl Extractor for Headers<'_> {
    fn get(&self, key: &str) -> Option<&str> {
        self.0.get(key)?.to_str().ok()
    }
    fn keys(&self) -> Vec<&str> {
        self.0.keys().map(|k| k.as_str()).collect()
    }
}

/// One span around each request, and one line at its end.
async fn observe(req: Request, next: Next) -> Response {
    let route = req.extensions().get::<MatchedPath>().map_or("none", |p| p.as_str()).to_string();
    let span = info_span!("request", method = %req.method(), route);
    let parent = global::get_text_map_propagator(|p| p.extract(&Headers(req.headers()))); // reads the header traceparent
    let _ = span.set_parent(parent);
    async move {
        let start = Instant::now();
        let res = next.run(req).await;
        info!(status = res.status().as_u16(), ms = start.elapsed().as_millis() as u64, "done");
        res
    }
    .instrument(span)
    .await
}

#[tracing::instrument] // a span for each call, with the arguments as fields
async fn find_book(id: u32) -> Option<&'static str> {
    tokio::time::sleep(Duration::from_millis(30)).await; // stands for the query
    (id == 1).then_some("Dune")
}

async fn book(Path(id): Path<u32>) -> Result<&'static str, StatusCode> {
    match find_book(id).await {
        Some(title) => Ok(title),
        None => {
            warn!(id, "somebody asked for a book we do not have");
            Err(StatusCode::NOT_FOUND)
        }
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    global::set_text_map_propagator(TraceContextPropagator::new());
    let provider = SdkTracerProvider::builder().with_simple_exporter(Print).build();
    let level = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));
    let json = tracing_subscriber::fmt::layer().json().flatten_event(true).without_time().with_target(false).with_span_list(false);
    tracing_subscriber::registry()
        .with(level)
        .with(json)
        .with(tracing_opentelemetry::layer().with_tracer(provider.tracer("library")).with_filter(tracing::level_filters::LevelFilter::INFO))
        .init();

    let app = Router::new().route("/books/{id}", get(book)).layer(middleware::from_fn(observe));''' + SERVE + '''
    axum::serve(listener, app).await?;
    Ok(())
}
'''

METRICS = '''
use std::time::{Duration, Instant};

use axum::{Router, extract::{MatchedPath, Path, Request}, http::StatusCode, middleware::{self, Next}, response::Response, routing::get};
use metrics::{counter, gauge, histogram};
use metrics_exporter_prometheus::{Matcher, PrometheusBuilder};

/// Counts down when it is dropped, also when the client leaves in the middle.
struct InFlight;

impl InFlight {
    fn new() -> Self {
        gauge!("http_in_flight").increment(1.0);
        InFlight
    }
}

impl Drop for InFlight {
    fn drop(&mut self) {
        gauge!("http_in_flight").decrement(1.0);
    }
}

async fn measure(req: Request, next: Next) -> Response {
    // the pattern /books/{id} and not the path /books/17, or each book would get its own row
    let route = req.extensions().get::<MatchedPath>().map_or("none".to_string(), |p| p.as_str().to_string());
    let method = req.method().to_string();
    let _in_flight = InFlight::new();
    let start = Instant::now();
    let res = next.run(req).await;
    let status = res.status().as_u16().to_string();
    counter!("http_requests_total", "method" => method, "route" => route.clone(), "status" => status).increment(1);
    histogram!("http_seconds", "route" => route).record(start.elapsed());
    res
}

async fn book(Path(id): Path<u32>) -> Result<&'static str, StatusCode> {
    if id % 10 == 0 {
        tokio::time::sleep(Duration::from_millis(300)).await; // each tenth book lies in the cellar
    }
    if id > 50 { Err(StatusCode::NOT_FOUND) } else { Ok("a book") }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let handle = PrometheusBuilder::new()
        .set_buckets_for_metric(Matcher::Full("http_seconds".into()), &[0.01, 0.1, 0.5, 1.0])?
        .install_recorder()?;
    let app = Router::new()
        .route("/books/{id}", get(book))
        .layer(middleware::from_fn(measure))
        .route("/metrics", get(move || async move { handle.render() }));''' + SERVE + '''
    axum::serve(listener, app).await?;
    Ok(())
}
'''

M4 = '''
CREATE TABLE jobs (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind      text NOT NULL,
    data      jsonb NOT NULL,
    attempts  int NOT NULL DEFAULT 0,
    run_at    timestamptz NOT NULL DEFAULT now(),   -- not before this moment
    state     text NOT NULL DEFAULT 'waiting' CHECK (state IN ('waiting', 'done', 'dead')),
    error     text
);
CREATE INDEX jobs_waiting_idx ON jobs (run_at) WHERE state = 'waiting';
'''

JOBS = '''
use std::time::Duration;

use serde_json::Value;
use sqlx::PgPool;
use tracing::{info, warn};

const MAX_ATTEMPTS: i32 = 3;

/// Takes one waiting job and does it. False means that there was nothing to do.
pub async fn work_once(db: &PgPool, worker: u32) -> Result<bool, sqlx::Error> {
    let mut tx = db.begin().await?;
    let job = sqlx::query!(
        "SELECT id, data, attempts FROM jobs
         WHERE state = 'waiting' AND run_at <= now()
         ORDER BY run_at, id
         LIMIT 1
         FOR UPDATE SKIP LOCKED" // rows that another worker holds are passed over
    )
    .fetch_optional(&mut *tx)
    .await?;
    let Some(job) = job else { return Ok(false) };

    let attempt = job.attempts + 1;
    match send_mail(&job.data, attempt).await {
        Ok(()) => {
            sqlx::query!("UPDATE jobs SET state = 'done', attempts = $2 WHERE id = $1", job.id, attempt).execute(&mut *tx).await?;
            info!(worker, job = job.id, attempt, "done");
        }
        Err(e) => {
            let state = if attempt >= MAX_ATTEMPTS { "dead" } else { "waiting" };
            sqlx::query!(
                "UPDATE jobs SET state = $2, attempts = $3, error = $4, run_at = now() + make_interval(secs => $5) WHERE id = $1",
                job.id, state, attempt, e, 0.2 * 2f64.powi(attempt) // 0.4 s, then 0.8 s. Minutes in real life
            )
            .execute(&mut *tx)
            .await?;
            warn!(worker, job = job.id, attempt, state, "failed: {e}");
        }
    }
    tx.commit().await?;
    Ok(true)
}

/// Works until there is nothing left, then looks again after a short pause.
pub async fn run(db: PgPool, worker: u32) {
    loop {
        match work_once(&db, worker).await {
            Ok(true) => {}
            Ok(false) => tokio::time::sleep(Duration::from_millis(100)).await,
            Err(e) => {
                warn!("the queue: {e}");
                tokio::time::sleep(Duration::from_secs(1)).await;
            }
        }
    }
}

/// Stands for the mail provider. Zoe's address never works, ravi's works at the second attempt.
async fn send_mail(data: &Value, attempt: i32) -> Result<(), String> {
    tokio::time::sleep(Duration::from_millis(50)).await;
    match data["to"].as_str() {
        Some("zoe") => Err("no such address".into()),
        Some("ravi") if attempt == 1 => Err("the provider is busy".into()),
        _ => Ok(()),
    }
}
'''

JOBS_MAIN = '''
mod jobs;

use axum::{Router, extract::{Path, State}, http::StatusCode, routing::post};
use serde_json::json;
use sqlx::PgPool;

/// The loan and the wish to send a mail are written together, or not at all.
async fn lend(State(db): State<PgPool>, Path((book, member)): Path<(i64, String)>) -> Result<StatusCode, StatusCode> {
    let oops = |_| StatusCode::INTERNAL_SERVER_ERROR;
    let mut tx = db.begin().await.map_err(oops)?;
    let n = sqlx::query!("UPDATE books SET copies = copies - 1 WHERE id = $1 AND copies > 0", book).execute(&mut *tx).await.map_err(oops)?;
    if n.rows_affected() == 0 {
        return Err(StatusCode::CONFLICT); // rolled back, so no mail either
    }
    sqlx::query!("INSERT INTO loans (book_id, member, due) VALUES ($1, $2, current_date + 14)", book, member).execute(&mut *tx).await.map_err(oops)?;
    sqlx::query!("INSERT INTO jobs (kind, data) VALUES ('loan_mail', $1)", json!({ "to": member, "book": book })).execute(&mut *tx).await.map_err(oops)?;
    tx.commit().await.map_err(oops)?;
    Ok(StatusCode::CREATED)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt().without_time().with_target(false).init();
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;
    sqlx::query!("INSERT INTO books (title, copies) VALUES ('Dune', 4)").execute(&db).await?;
    for worker in 1..=2 {
        tokio::spawn(jobs::run(db.clone(), worker));
    }
    let app = Router::new().route("/books/{id}/loans/{member}", post(lend)).with_state(db);''' + SERVE + '''
    axum::serve(listener, app).await?;
    Ok(())
}
'''

STOP = '''
use std::{sync::{Arc, atomic::{AtomicBool, Ordering}}, time::Duration};

use axum::{Router, extract::State, http::StatusCode, routing::get};
use tokio::{signal::unix::{SignalKind, signal}, time::{sleep, timeout}};
use tokio_util::{sync::CancellationToken, task::TaskTracker};
use tracing::{info, warn};

async fn report() -> &'static str {
    sleep(Duration::from_secs(1)).await;
    "the report"
}

/// May new visitors be sent here?
async fn ready(State(leaving): State<Arc<AtomicBool>>) -> StatusCode {
    if leaving.load(Ordering::Relaxed) { StatusCode::SERVICE_UNAVAILABLE } else { StatusCode::OK }
}

/// A worker that finishes the job in its hands and takes no new one.
async fn worker(stop: CancellationToken) {
    let mut n = 0;
    while !stop.is_cancelled() {
        n += 1;
        sleep(Duration::from_millis(400)).await; // one job
    }
    info!(jobs = n, "worker: finished the last job, going home");
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt().without_time().with_target(false).init();
    let (leaving, stop, tasks) = (Arc::new(AtomicBool::new(false)), CancellationToken::new(), TaskTracker::new());
    tasks.spawn(worker(stop.clone()));

    let app = Router::new()
        .route("/report", get(report))
        .route("/live", get(|| async { "ok" }))
        .route("/ready", get(ready))
        .with_state(leaving.clone());''' + SERVE + '''

    let mut term = signal(SignalKind::terminate())?; // what docker stop and Kubernetes send
    let goodbye = {
        let stop = stop.clone();
        async move {
            tokio::select! {
                _ = term.recv() => {}
                _ = tokio::signal::ctrl_c() => {}
            }
            info!("asked to stop: not ready any more, but still answering");
            leaving.store(true, Ordering::Relaxed);
            sleep(Duration::from_millis(500)).await; // time for the load balancer to notice. Some seconds in real life
            info!("no new connections from now on");
            stop.cancel();
        }
    };
    let server = tokio::spawn(axum::serve(listener, app).with_graceful_shutdown(goodbye).into_future());

    stop.cancelled().await;
    tasks.close();
    let rest = async {
        let _ = server.await; // open requests
        tasks.wait().await; // background tasks
    };
    match timeout(Duration::from_secs(10), rest).await {
        Ok(()) => info!("everything is finished, bye"),
        Err(_) => warn!("10 seconds are over, leaving anyway"),
    }
    Ok(())
}
'''

LOAD = '''
use std::{sync::Arc, time::Duration};

use axum::{BoxError, Router, error_handling::HandleErrorLayer, http::{StatusCode, header::RETRY_AFTER}, response::IntoResponse, routing::get};
use tokio::sync::Semaphore;
use tower::{ServiceBuilder, limit::GlobalConcurrencyLimitLayer, load_shed::LoadShedLayer};

/// A search that needs one of 4 places for 200 ms. Everybody else waits in line.
async fn search(places: Arc<Semaphore>) -> &'static str {
    let _place = places.acquire().await.unwrap();
    tokio::time::sleep(Duration::from_millis(200)).await;
    "found"
}

async fn too_much(_: BoxError) -> impl IntoResponse {
    (StatusCode::SERVICE_UNAVAILABLE, [(RETRY_AFTER, "2")], "too busy, try again soon")
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let (a, b) = (Arc::new(Semaphore::new(4)), Arc::new(Semaphore::new(4)));
    let shed = ServiceBuilder::new()
        .layer(HandleErrorLayer::new(too_much)) // turns the error of the next layer into an answer
        .layer(LoadShedLayer::new()) // full? say no at once instead of waiting
        .layer(GlobalConcurrencyLimitLayer::new(12)); // 4 at work and 8 in line

    let app = Router::new()
        .route("/open", get(move || search(a.clone())))
        .route("/guarded", get(move || search(b.clone())).layer(shed))
        .route("/live", get(|| async { "ok" }));''' + SERVE + '''
    axum::serve(listener, app).await?;
    Ok(())
}
'''

TUNED = '''
[profile.release]
lto = "fat"          # look at all crates together
codegen-units = 1    # one piece, more to optimise
strip = true         # no names of functions in the file
'''

SPEED = '''
use std::time::Instant;

use serde::Serialize;

#[derive(Serialize)]
struct Book {
    id: u32,
    title: String,
    copies: u32,
}

fn main() {
    let books: Vec<Book> = (0..100_000).map(|id| Book { id, title: format!("Book number {id}"), copies: id % 7 }).collect();
    let start = Instant::now();
    let text = serde_json::to_string(&books).unwrap();
    println!("{} KB of JSON in {:.1} ms", text.len() / 1000, start.elapsed().as_secs_f64() * 1000.0);
}
'''

DOCKER = '''
FROM rust:1.101-slim-trixie AS build
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
RUN mkdir src && echo "fn main() {}" > src/main.rs && touch src/lib.rs && cargo build --release
COPY . .
RUN touch src/main.rs src/lib.rs && SQLX_OFFLINE=true cargo build --release --locked

FROM gcr.io/distroless/cc-debian13:nonroot
COPY --from=build /app/target/release/library /library
EXPOSE 3000
ENTRYPOINT ["/library"]
'''

REL = dict(MIG, **{'src/lib.rs': FULL_LIB, 'src/main.rs': LIB_MAIN, 'src/error.rs': ERR, 'src/password.rs': PASSWORD, 'src/session.rs': SESSION,
                   'src/member.rs': MEMBER, 'src/loans.rs': LOANS, 'src/limit.rs': LIMIT, 'Cargo.toml': MANIFEST + TUNED})
SIZE = "stat -c %s $CARGO_TARGET_DIR/{}/library | awk '{{printf \"library: %.1f MB\\n\", $1/1000000}}'"
SIZE_CMDS = [
    ('cargo build -q; ' + SIZE.format('debug'), 'cargo build'),
    ("cp Cargo.toml full.txt; sed '/^\\[profile.release\\]/,$d' full.txt > Cargo.toml; cargo build --release -q; cp full.txt Cargo.toml; " + SIZE.format('release'), 'cargo build --release      # without a profile'),
    ('cargo build --release -q; ' + SIZE.format('release'), 'cargo build --release      # with the profile below')]


K.lesson('config', 'Settings that are checked before the doors open', fill('''
<p>Before a plane takes off, the crew goes through a list. Fuel, flaps, doors. They do this at the gate and not in the air, although each of them has flown for twenty years. If something is wrong, everybody stays on the ground, and that is annoying and harmless.</p>
<p>So far our library has lived on your laptop. In this chapter it moves to a server, where it runs day and night and nobody looks at the screen. Not one new feature for the visitors is added. We build everything around them: settings, logs, numbers, a queue for slow work, a polite end, a limit for bad days, and a small file to ship. The list before the start comes first. A program has an advantage over a crew here. It can go through the list in a millisecond, and it never leaves out a line because it is tired.</p>
<h3>Why settings do not belong in the code</h3>
<p>The same program runs on your machine, on a test server and in production. The database is a different one each time. If its address stands in the code, you build three programs, and the one you have tested is not the one that runs. So the program is built once, and everything that differs comes from outside. The usual way is the <b>environment</b>, a set of names with texts that the operating system hands to each program at its start.</p>
<p>The texts are the difficult part. The environment knows no numbers and no required fields. If the pool size is missing, a careless program takes 0, and it does so silently. Read somewhere in the middle of the code, a missing value is noticed only when somebody comes to this place, perhaps after four days.</p>
<h3>One struct, filled at the start</h3>
<p>The remedy is a type. All settings are read in one place, turned into numbers and times, checked, and put into a struct <code>Config</code>. If anything is wrong, the program ends before it opens the port.</p>
[[config]]
<p>The first start has an address and a pool size. The port and the time limit were not given, so the defaults apply. In the second start three things are wrong, and all three are reported at once. That is a small kindness with a large effect. If the program stopped at the first problem, you would deploy, wait, read, repair, and deploy again, three times over. The exit code 1 tells the platform that the start has failed. A good platform then keeps the old version running.</p>
<p>Look at how a value that cannot be read is reported. The message names the variable, and the text behind it is left out. The text might be a password that somebody has put into the wrong field, and error messages end up in logs.</p>
<h3>A type that keeps its mouth shut</h3>
<p>The address of the database contains a password. In the output stands <code>database_url: ***</code>. The type <code>Secret</code> wraps the text and has its own <code>Debug</code>, which writes three stars. Now you can print the whole configuration at the start, and that is very useful, since you can see with which numbers the program is running. The secret stays out of it. The compiler helps too. <code>Secret</code> has no <code>Display</code>, so <code>println!("{}", config.database_url)</code> does not compile.</p>
<p>Whoever needs the text calls <code>open()</code>. This word can be searched for. In a review you look at the three places where it appears and know where the secret goes. The crate <code>secrecy</code> offers such a type ready made and also wipes the memory when it is dropped.</p>
<h3>Where the values come from</h3>
<p>On your laptop they come from a file named <code>.env</code> or from the shell. This file belongs into <code>.gitignore</code>, and next to it you keep an <code>.env.example</code> with names and harmless values, so that a new colleague knows what is needed. On the server the platform sets the variables. For secrets it has a separate store, from which it passes them to the program. Some platforms put them into files instead. Then a variable such as <code>DATABASE_URL_FILE</code> names the path, and your <code>Config</code> reads the file.</p>
<p>What belongs into the settings, and what does not? The address of the database, the port, the size of the pool, the limits, the level of the log. All of these differ between places or are changed on a bad day without a new build. The longest loan of 28 days is a rule of the library. It is the same everywhere, so it stays in the code as a constant, where a test guards it. If you make everything adjustable, nobody can say any more what the program does.</p>
<p>Choose defaults that are safe, not ones that are comfortable. If the variable for the log level is missing, <code>info</code> is a good choice. If the variable that switches on the test login is missing, the answer must be off. And for the address of the database there is no default at all. A default such as <code>localhost</code> looks helpful on the laptop, and on the server it turns a clear message into a long search.</p>
<h3>Changing a value while it runs</h3>
<p>The settings are read once. For a new value the program is started again, and with the polite stop of a later lesson nobody notices. Programs that read their settings anew while running have a hard task, since half of the requests see the old value and half the new. For switches that must work at once, such as turning off a feature, use a table in the database or a service for feature flags, and keep that apart from the configuration.</p>
<p>One belief should be cleared away. The environment is not a safe. Every program started by your program can read it, and some error reports send it along. It is better than the source code, because it is not copied to every laptop. For high demands use a store for secrets that gives out passwords which live only for some hours.</p>
<p>The rule for the start is simple. A program that cannot work should say so at once, with all the reasons, and not try to fly.</p>
''', config=prog('config', {'src/main.rs': CONFIG_MAIN, 'src/config.rs': CONFIG}, [
   ('DATABASE_URL=postgres://library:hunter2@db/library POOL_SIZE=5 cargo run -q', 'DATABASE_URL=postgres://library:hunter2@db/library POOL_SIZE=5 cargo run'),
   ('PORT=eighty POOL_SIZE=0 cargo run -q; echo "exit code $?"', 'PORT=eighty POOL_SIZE=0 cargo run; echo "exit code $?"')], notes={
   'src/config.rs': {'pub fn open(&self)': 'The only way to the text, and easy to find.', 'f.write_str("***")': 'What appears when somebody prints the struct.', 'fn read<T: FromStr>': 'Works for every type that can be made from a text.', 'if pool_size == Some(0)': 'A number can be readable and still make no sense.'},
   'src/main.rs': {'std::process::exit(1)': 'Everything except 0 means that the start has failed.'}}, title='A good start and a refused one')),
 kw=['configuration', 'environment variable', 'Config', 'Secret', 'Debug', 'secrecy', '.env', 'exit code', 'fail fast', 'feature flag'])

K.lesson('logs', 'Logs that a machine can search, and a thread through the maze', fill('''
<p>A ship's log is written at sea by whoever is on watch. "Four o'clock, wind from the west, course changed." Nobody reads it on a good day. After an accident it is the first thing that people ask for, and then everything depends on whether the entries have a time, whether they are complete, and whether you can tell which ship they are from.</p>
<p>Your service needs such a book. It differs from the ship's in the number of its authors. On a ship one person writes after another. In a service two hundred requests write into the same book at the same moment, and their lines are mixed together like the pages of two hundred diaries. The most important question for each line is therefore: to which request does it belong?</p>
<h3>From sentences to fields</h3>
<p>A line such as <code>GET /books/7 took 31ms, not found</code> is pleasant for a person and hard for a machine. If you want all requests slower than 500 ms, somebody has to cut the sentences apart. So a service writes <b>structured logs</b>: each line is a small JSON object with named fields. The programs that collect logs can then filter by <code>status</code> and sort by <code>ms</code> as in a table.</p>
<p>In Rust the crate <code>tracing</code> does this. You write <code>info!(status, ms, "done")</code>, and a subscriber decides what it looks like. On the laptop that is a coloured line, on the server JSON. The code in the handlers stays the same.</p>
<h3>Spans tie the lines together</h3>
<p>A <b>span</b> is a piece of time with a name, a beginning and an end. We open one for each request, with method and route as its fields. Every line that is written inside belongs to it and carries these fields automatically. The handler does not have to know the route to have it in its log.</p>
<p>Spans can lie inside each other. A function with <code>#[tracing::instrument]</code> opens its own span within that of the request. So you get more than lines. You get a tree with times, and it is called a <b>trace</b>.</p>
[[viz]]
<p>Play the setting with a query for each title. The log says that the request took 75 ms and nothing else. In the picture you see six thin bars one after the other. This is the N plus 1 problem from the chapter on data, and in a trace you recognise it at a glance. Then fetch all titles in one query.</p>
<h3>Across the borders of a program</h3>
<p>In many companies a request passes through several services. The front page asks the library, the library asks the payment service. Each writes its own log on its own server. To put the trace together again, all of them must use the same number. The standard for this is the header <code>traceparent</code>. It contains a number for the whole trace and one for the span that made the call. Whoever receives it goes on with the same number.</p>
<p><b>OpenTelemetry</b> is a common format and a set of libraries for this, which nearly all tools understand. The program connects it with <code>tracing</code>. The finished spans are normally sent to a collector over the network. Here a small type prints them, so that you can see what would be sent.</p>
[[logs]]
<p>Take the first request. The header names the trace that ends with 4736 and the calling span <code>00f067aa0ba902b7</code>. In the last line of the log our request span has exactly this parent. The span <code>find_book</code> has the request as its parent and the same trace number. So a tool can draw the tree from three separate lines, even if they come from three servers.</p>
<p>The second request came without a header, so it began a new trace, and its parent is 0. In between you find the warning. Its own field is the id 7. Method and route were added by the span.</p>
<h3>Levels, and what is worth a line</h3>
<p>There are five levels: error, warn, info, debug and trace. Take <code>error</code> for something that a person has to look at. If nobody needs to do anything, it is not an error. A visitor who asks for a missing book is at most a <code>warn</code>, and in most services an <code>info</code>. When the word error appears a thousand times a day, nobody sees the one that matters. In the function <code>main</code> the level is read from <code>RUST_LOG</code>. With <code>RUST_LOG=info,sqlx=debug</code> you see the queries of sqlx and only of sqlx, without a new build.</p>
<p>One line at the end of each request is a good measure, with method, route, status, time and the id of the member. Add lines for decisions that you will want to understand later. Leave out "entering function". The span shows that already.</p>
<h3>What must not be in there</h3>
<p>Passwords, tokens, cookies and complete bodies. You know the story from the chapter on logins, in which hundreds of millions of passwords had landed in logs. With <code>#[instrument]</code> there is a special trap. It records all arguments of the function. For a function that takes a password write <code>#[instrument(skip(password))]</code>, or better <code>skip_all</code>, and name the fields that you want.</p>
<h3>Costs</h3>
<p>A line of 200 bytes at 1,000 requests per second makes 17 GB a day, and most providers charge by the amount. Traces are larger still. So usually not all of them are kept. One of a hundred is often enough, plus all with errors. This is called sampling. The collector can decide it at the end, when it knows whether the request was slow.</p>
<p>Writing costs time as well. By default each line goes straight to the standard output, and a slow terminal slows down the service. The crate <code>tracing-appender</code> moves the writing to a thread of its own. The program itself should write to the standard output and nowhere else. The platform collects it from there. Files with a date in their names, on a server that may disappear tomorrow, are a habit from another time.</p>
<p>For the real sending you replace the type <code>Print</code> by the exporter from the crate <code>opentelemetry-otlp</code> and give it the address of the collector. Use its batch mode, which collects spans and sends them in the background. And call <code>provider.shutdown()</code> at the end of the program, or the last spans are lost, which are usually the interesting ones.</p>
<p>Write each line for a person who does not know your code, at night, with a hurry and a search field.</p>
''', viz=viz('axvtrace'),
 logs=serve('logs', {'src/main.rs': LOGS}, [{'path': '/books/1', 'h': {'traceparent': '00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01'}, 'note': 'Another service calls us and sends its numbers along.'}, {'path': '/books/7', 'note': 'A request without a history.'}],
  notes={'src/main.rs': {'impl SpanExporter for Print': 'Takes the place of the exporter that sends spans to a collector.', 'p.as_str()).to_string();': 'The pattern of the route, not the address.', 'span.set_parent(parent)': 'Goes on with the trace of the caller.', '.instrument(span)': 'The span is open whenever this future is working.', '#[tracing::instrument]': 'Opens a span for each call.', 'EnvFilter::try_from_default_env()': 'Reads RUST_LOG. Without it the level is info.', '.json()': 'One JSON object per line.'}}, title='JSON lines and spans')),
 kw=['tracing', 'structured logging', 'JSON', 'span', 'instrument', 'OpenTelemetry', 'traceparent', 'OTLP', 'RUST_LOG', 'EnvFilter', 'log level', 'sampling'])

K.lesson('metrics', 'Numbers that tell you before the visitors do', fill('''
<p>In a car there is a lamp for the oil and a needle for the temperature. They do not tell you which screw is loose. They tell you that something is wrong while there is still time to stop. To find the screw you open the bonnet. Nobody drives with an open bonnet.</p>
<p>Logs and traces are the look under the bonnet. For the dashboard we need <b>metrics</b>: a few numbers that are counted all the time and cost almost nothing. A log line describes one event. A metric adds up a million of them into one number. The comparison has a gap. A car has one driver who always looks at the lamps. Nobody sits in front of your charts at night, so a machine has to watch the numbers and wake somebody.</p>
<h3>Three kinds of numbers</h3>
<p>A <b>counter</b> only goes up: requests since the start, errors since the start. Its value alone says little. What matters is how quickly it rises. A <b>gauge</b> goes up and down: requests in progress, connections in use, jobs in the queue. A <b>histogram</b> sorts times into buckets: how many requests were quicker than 10 ms, how many quicker than 100. Why buckets and not simply an average?</p>
[[viz]]
<p>Ninety-five requests take 20 ms and five take 900. The mean is 64 ms, and that looks good on a chart. But no visitor waited 64 ms. Most waited for 20 and some for nearly a second. So people look at <b>percentiles</b>. Sort all times. The value at place 99 of 100 is called p99, and it says that 99 of 100 requests were not slower. Here it is 900 ms. The number p50 is the middle one, 20 ms. If a page makes ten requests, about every tenth visitor meets one of the slowest percent. So these are not a rare special case.</p>
<h3>Counting in Axum</h3>
<p>The crate <code>metrics</code> offers the macros, and a second crate shows the numbers in the format of <b>Prometheus</b>. This is a widely used program that fetches the numbers from all services, every 15 seconds for instance, stores them, and draws charts. It comes to us and reads the address <code>/metrics</code>. If it cannot reach us, it knows that too.</p>
[[metrics]]
<p>Read the numbers from top to bottom. Four requests came, three with 200 and one with 404. At the moment nothing is in progress. In the histogram each bucket contains all smaller ones. Up to 0.01 seconds there are 3, up to 0.1 still 3, and up to 0.5 there are 4. So the fourth request took between 100 and 500 ms, and it was the book from the cellar. The sum is about 0.3 seconds.</p>
<p>The requests to <code>/metrics</code> itself do not appear, because this route was added after the layer. In production you put this address on a second port that is not reachable from outside. It tells strangers how much is going on.</p>
<h3>The mistake that breaks the metrics</h3>
<p>Each combination of labels gets its own row. We use <code>MatchedPath</code>, so all books share the route <code>/books/{id}</code>. If you took the address itself, <code>/books/1</code> and <code>/books/2</code> would be two rows, and with a million books a million. Then add a label for the member, and Prometheus runs out of memory before your service does. The number of different values is called <b>cardinality</b>. Labels are for things of which there are few: method, route, status, region. Whatever has an id belongs into the log.</p>
<p>A second mistake is harder to see. If the client leaves in the middle, the handler is dropped, and the lines after <code>next.run</code> are never reached. A gauge that was raised before and should be lowered after would then only climb. For this reason the counting down is in the <code>Drop</code> of a small type. It runs on every way out, as the rollback of a transaction does.</p>
<h3>Which numbers you need</h3>
<p>Begin with three for each route: how many requests, how many errors, how long. Then one for each thing that can run out: connections of the pool, places in the queue, memory. sqlx tells you <code>db.size()</code> and <code>db.num_idle()</code>. With these you can answer the first questions of a bad night: since when, where, and is it us or somebody behind us.</p>
<p>Two or three numbers from the subject itself are worth more than fifty technical ones. How many loans per hour? If this number falls to zero on a Monday morning while all technical charts are green, something is broken that no other number shows. Maybe the button on the page is gone.</p>
<h3>When somebody should be woken</h3>
<p>An alarm belongs on what the visitors feel, for example more than 1 percent errors for five minutes, or p99 above one second. It does not belong on "processor at 80 percent". That may be perfectly healthy. Each alarm needs an action. If the person who is woken can only look and go back to bed, delete the alarm. Too many of them have the same effect as flaky tests, as the next story shows.</p>
[[story]]
<p>There is one more trap in the measuring itself. During the big Slack failure of January 2021, most threads of the web servers were waiting for a disturbed network. Waiting needs no processor. The processor looked idle, and an automatic rule switched servers off in the middle of the emergency. So choose for each automatic rule a number that means what you think it means. For a service that mostly waits, the number of requests in progress says more than the processor.</p>
<p>Costs are small: a counter is an addition in memory, and the page <code>/metrics</code> is made only when somebody asks. The histogram needs a decision from you, the borders of the buckets. Put them where you will ask questions. If your promise is 500 ms, there must be a border at 0.5. Otherwise nobody can say how many requests kept it.</p>
<p>So put three lamps into the dashboard, and make sure that somebody hears them. For all the rest open the bonnet.</p>
''', viz=viz('axvhist'),
 metrics=serve('metrics', {'src/main.rs': METRICS}, [{'path': '/books/1'}, {'path': '/books/2'}, {'path': '/books/10', 'note': 'A book from the cellar.'}, {'path': '/books/99'}, {'path': '/metrics', 'note': 'What Prometheus would fetch.'}],
  notes={'src/main.rs': {'impl Drop for InFlight': 'Runs on every way out, also when the client hangs up.', '.map_or("none".to_string()': 'Without a route all addresses share the word none. An attacker cannot create rows by guessing addresses.', 'histogram!("http_seconds"': 'Sorts the time into a bucket.', '&[0.01, 0.1, 0.5, 1.0]': 'The borders of the buckets in seconds.', '.route("/metrics"': 'Added after the layer, so it does not count itself.'}}, title='Counting requests'),
 story=story('97 mails that nobody read', '1 August 2012, Knight Capital', '<p>Knight Capital traded shares with a program that sent orders to the exchanges. New code had been installed wrongly in late July, and an old part of the program came back to life. Before the market opened, an internal system sent 97 mails that pointed to an error in this program. They were not made as alarms, and nobody acted on them. In the first 45 minutes of trading the program sent more than four million orders while it tried to fill 212. The company lost more than 460 million dollars.</p>', 'https://www.sec.gov/news/press-release/2013-222')),
 kw=['metrics', 'Prometheus', 'counter', 'gauge', 'histogram', 'percentile', 'p99', 'MatchedPath', 'cardinality', 'alert', 'Knight Capital', 'Slack'])

K.lesson('jobs', 'Work that can wait goes into a queue', fill('''
<p>In a good restaurant the waiter takes your order, pins a note above the kitchen hatch, and comes back to the guests. He does not stand beside the stove until your fish is done. If a cook is ill, the note still hangs there, and another one takes it. The guests notice nothing, except that it takes a little longer.</p>
<p>When a book is lent, Asha should get a mail. The mail provider needs a second, sometimes ten, and sometimes he does not answer at all. If the handler waits for him, Asha waits too, and when he fails, her loan fails, although a loan has nothing to do with a mail. So we pin up a note. It is called a <b>job</b>, the board is a <b>queue</b>, and a <b>worker</b> takes one note after the other. The picture is accurate, down to the one thing that can go wrong: two cooks who grab the same note.</p>
<h3>Why spawn is not enough</h3>
<p>The short way is <code>tokio::spawn(send_mail(...))</code>. The handler answers at once and the mail is sent in the background. It works until the first restart. The task lives in the memory of the program, and at the end of the program it is gone, without a trace. If the mail fails, nobody tries again. For work that may be lost, such as warming up a cache, <code>spawn</code> is fine. A reminder about a fine may not be lost.</p>
<h3>The note and the loan in one stroke</h3>
<p>The board has to survive a restart, and we already have a place for that, PostgreSQL. This also solves a problem that is easily missed. Suppose the loan is stored and then the program dies before it can write the note. Asha has the book and never gets a mail. In the other order she gets a mail about a loan that does not exist. With a table for the jobs, both writes stand in the same transaction. Either both are there or none. This pattern is known as the <b>outbox</b>. The chapter on messages in System Design treats it for large systems with several services. Here it is one more <code>INSERT</code>.</p>
[[sql]]
<h3>Two workers and no collision</h3>
[[viz]]
<p>The worker looks for a waiting job with <code>FOR UPDATE SKIP LOCKED</code>. You know the first half from the chapter on races: it locks the row. The second half says what happens with rows that somebody else has locked. They are passed over, as if they were not there. So the second worker takes the next job and does not wait. In the animation you can see it. Each takes a different one, and with more workers the pile shrinks faster.</p>
<p>The lock is held as long as the transaction is open, while the mail is being sent. If the program dies in the middle, the connection breaks, PostgreSQL rolls back, and the job is free again. Nobody has to clean up.</p>
[[jobs]]
<p>Follow the three loans. The mail for Asha is sent at the first attempt. For Ravi the provider is busy. The job goes back to waiting with a <code>run_at</code> a little in the future, and the second attempt succeeds. It may well be the other worker who does it. Zoe has an address that does not exist. After three attempts the job is <code>dead</code>. It stays in the table with its error, so that a person can look at it.</p>
<p>In all three cases the visitor got 201 at once. The last loan, for a book that does not exist, was refused, and the table shows no fourth job. The note was rolled back together with the loan.</p>
<h3>Try again, but wait longer each time</h3>
<p>The pause doubles after each failure. If the provider is overloaded, a thousand jobs that come back every second would keep him on the ground. In the program the pauses are 0.4 and 0.8 seconds, so that you do not have to wait. In a real service begin with a minute and allow perhaps ten attempts. Add a small random part to each pause, or all jobs that failed together will come back together.</p>
<p>Not every error deserves a second attempt. "No such address" will still be true tomorrow. A better version tells the two kinds apart and gives up at once on the hopeless ones.</p>
<h3>Twice is possible</h3>
<p>Imagine that the mail has gone out and the program dies before the <code>commit</code>. The job is waiting again and the next worker sends the mail a second time. No order of the steps can prevent this. You can only choose whether in doubt it is sent twice or not at all. Queues choose twice, and this is called <b>at least once</b>. So a job should be made in such a way that a second run does no harm. For mails you give the provider a number for the message, here the id of the job, and he ignores a number that he knows already. For payments this is a duty.</p>
<h3>How far does the table carry</h3>
<p>A table with a partial index on the waiting rows copes with hundreds of jobs per second. That is far more than most services need. The big advantage is that there is nothing new to run, to back up and to watch. One weakness of our version is that a connection is busy while a job is running. For jobs of minutes, mark the row as taken, commit, do the work, and commit again. Then you need a rule for jobs whose worker has died, for instance that a job taken an hour ago is free again.</p>
<p>When there are thousands per second, or when many different services want to read the same messages, a system made for it is better, such as RabbitMQ, NATS or Kafka. Do not begin with it. There are also crates that provide a finished queue on PostgreSQL, and after you have understood these forty lines, you can judge them.</p>
<p>Two numbers belong on the dashboard. How old is the oldest waiting job, and how many are dead? If the first one grows, there are too few workers. If the second one grows, somebody has to read the errors. A queue that nobody watches is a cupboard into which one throws things.</p>
<p>Say yes to the visitor when the promise is stored safely, and keep the promise afterwards.</p>
''', viz=viz('axvqueue'),
 sql=show('migrations/20261204090000_jobs.sql', M4.strip(), at(M4.strip(), {'data      jsonb': 'What the worker needs to know. Ids are better than copies of whole rows.', 'run_at    timestamptz': 'For failed jobs this lies in the future.', "'waiting', 'done', 'dead'": 'dead means that a person should look at it.', "WHERE state = 'waiting'": 'The index holds only the waiting rows, so it stays small although the table grows.'}), 'sql'),
 jobs=serve('jobs', dict(MIG, **{'migrations/20261204090000_jobs.sql': M4, 'src/main.rs': JOBS_MAIN, 'src/jobs.rs': JOBS}), [
  {'m': 'POST', 'path': '/books/1/loans/asha', 'wait': 0.4}, {'m': 'POST', 'path': '/books/1/loans/ravi', 'wait': 0.9, 'note': 'The provider is busy at the first attempt.'}, {'m': 'POST', 'path': '/books/1/loans/zoe', 'wait': 2.2, 'note': 'An address that does not exist.'},
  {'m': 'POST', 'path': '/books/7/loans/asha', 'wait': 0.3, 'note': 'A book that does not exist.'},
  {'sql': 'SELECT id, data, attempts, state, error FROM jobs ORDER BY id'}], pg=True, only=['src/jobs.rs', 'src/main.rs'], notes={
   'src/jobs.rs': {'FOR UPDATE SKIP LOCKED': 'Lock this row, pass over the locked ones.', 'let Some(job) = job else': 'Nothing to do at the moment.', 'let state = if attempt': 'After the third failure nobody tries again.', '0.2 * 2f64.powi(attempt)': 'The pause doubles with each attempt.', 'Ok(false) => tokio::time::sleep': 'Looks again after a moment. LISTEN and NOTIFY of PostgreSQL would save the asking.'},
   'src/main.rs': {'for worker in 1..=2': 'Two workers inside the service. They could also run in a program of their own.', 'INSERT INTO jobs': 'In the same transaction as the loan.'}}, title='A loan, a note, and two workers')),
 kw=['job queue', 'SKIP LOCKED', 'worker', 'outbox', 'retry', 'backoff', 'at least once', 'idempotent', 'dead letter', 'tokio::spawn', 'RabbitMQ', 'Kafka'])

K.lesson('stop', 'Leave politely when you are asked to', fill('''
<p>A shop closes at six. Five minutes before, a voice says that the shop is about to close. At six the door is locked, and whoever is inside may still pay. Then the staff count the money and go home. In a badly run shop somebody turns off the light at six, with eleven people between the shelves.</p>
<p>Programs are stopped more often than you think. With each new version the old one has to go, at some companies twenty times a day. A platform moves programs from one machine to another whenever it likes. If each of these stops cuts off a few requests, you have a small failure twenty times a day, and all of them are your own work. The shop has one thing easier. Its opening hours hang on the door. In a network it takes some seconds until everybody knows that you are leaving.</p>
<h3>What the platform does</h3>
<p>Docker, Kubernetes and systemd all do the same. They send the program a <b>signal</b>, a short message from the operating system, by the name of <code>SIGTERM</code>. It means: please stop. Then they wait, 10 seconds with Docker, 30 with Kubernetes by default. If the program is still there, they send <code>SIGKILL</code>. This one cannot be answered, and the program is gone in the same instant.</p>
<p>A Rust program that does not care about <code>SIGTERM</code> is ended by it at once. All open requests break off. So there is something to do, and it has an order.</p>
[[viz]]
<p>Try the three programs. The one that does not listen loses two visitors. The second one closes the door at once and finishes what is running, and still it loses the one who arrives a second later. The load balancer, the program that spreads the visitors over the servers, has not yet noticed that this one is closing. The third one says that it is leaving, waits a moment with the door open, and only then closes it.</p>
<h3>Two questions, two addresses</h3>
<p>For the load balancer there is the address <code>/ready</code>. It answers whether new visitors may be sent here. As soon as the signal arrives, it says 503. Beside it there is <code>/live</code>, which answers whether the program is alive. If it stops answering, the platform starts it anew. People often use one address for both, and then a program that politely leaves is taken for dead and shot.</p>
<p>Keep <code>/live</code> stupid. If it asks the database and the database is slow for a minute, the platform restarts all copies of your service at the same time, and nothing gets better by it. <code>/ready</code> may look at what the program needs, with a short time limit.</p>
<h3>The whole sequence, for real</h3>
[[stop]]
<p>The report takes a second. While it is running, the signal comes. The next line of the log says that the program is not ready any more. <code>/ready</code> now gives 503, and <code>/live</code> still works, since the door is open. After half a second the door closes. The worker finishes the job in its hands and goes. A new visitor can no longer connect. And then look at the last answer. The report arrives, complete, from a program that stopped accepting anybody long ago. At the end it says that everything is finished, and it ends by itself.</p>
<h3>The parts</h3>
<p><code>with_graceful_shutdown</code> takes a future. As soon as it is ready, Axum accepts no new connection and waits for the running requests. Our future waits for the signal, sets the switch for <code>/ready</code>, and sleeps for half a second. In production the sleep has to be longer than the interval at which the load balancer asks, mostly 5 to 10 seconds.</p>
<p>Axum knows only its own requests. For the tasks that you have started yourself, there are two helpers from the crate <code>tokio-util</code>. A <code>CancellationToken</code> is a message to everybody: somebody calls <code>cancel()</code>, and all who hold a copy can see it. The worker looks at it between two jobs, never in the middle of one. A <code>TaskTracker</code> counts the tasks, and <code>wait()</code> ends when the last one is done. Without it <code>main</code> would return, and all tasks that are still running would vanish.</p>
<p>Around everything stands a limit of 10 seconds. Some request is always the longest. If one hangs, the program should decide by itself to leave, write a line about it, and not wait for <code>SIGKILL</code>. This limit plus the pause has to be shorter than the patience of the platform. With 10 seconds for the finish and 5 for the notice you need at least 15, so Docker has to be started with <code>--stop-timeout 20</code>.</p>
<h3>What cannot be saved</h3>
<p>Sometimes the light really does go out: a power cut, a full memory, a kernel that crashes. No program can be polite then. So the polite end is a comfort for the good days and no protection for the data. The data are protected by transactions and by the queue in the database. Build the service so that a hard stop at any moment does no harm, and then add the polite one, so that visitors do not notice the soft ones.</p>
<p>Connections that stay open for hours are another case. With WebSockets or a stream of events, waiting for the end is hopeless. Tell the clients that they should connect again, and close after a moment. They need the ability to reconnect anyway, because networks fail.</p>
<h3>Try it before it counts</h3>
<p>Start a long request, send the signal with <code>kill -TERM</code>, and look at what comes back. Then do the same on the test server, with a script that sends ten requests per second while you deploy. Count the answers that are not 200. Many teams believe for years that their releases are invisible, and the first count surprises them. A frequent reason lies outside of Rust. If the container starts the program through a shell, the shell receives the signal and does not pass it on. In the Dockerfile the form with brackets, <code>["/library"]</code>, avoids that.</p>
<p>Say that you are leaving, keep the door open for a moment, finish what is in your hands, and then go.</p>
''', viz=viz('axvstop'),
 stop=serve('stop', {'src/main.rs': STOP}, [{'path': '/ready'}, {'bg': 'r', 'path': '/report', 'wait': 0.1, 'note': 'A request that takes a second.'}, {'sig': 'TERM', 'wait': 0.1, 'note': 'The platform wants to stop us.'}, {'path': '/ready'}, {'path': '/live', 'wait': 0.6}, {'path': '/live', 'note': 'Now the door is closed.'}, {'join': 'r', 'wait': 0.3}],
  notes={'src/main.rs': {'async fn ready(': '503 means: send nobody here any more.', 'while !stop.is_cancelled()': 'Looks at the message between two jobs.', 'signal(SignalKind::terminate())?': 'From now on SIGTERM does not end the program by itself.', 'tokio::signal::ctrl_c()': 'The same way out on your laptop.', 'leaving.store(true': 'First say it.', 'with_graceful_shutdown(goodbye)': 'When goodbye is over, no new connections are accepted.', 'tasks.close();': 'No more tasks will be added, so wait may end.', 'match timeout(': 'Somebody has to end the waiting.'}}, title='A stop during a request')),
 kw=['graceful shutdown', 'SIGTERM', 'SIGKILL', 'with_graceful_shutdown', 'readiness', 'liveness', 'CancellationToken', 'TaskTracker', 'load balancer', 'Kubernetes', 'Docker', 'rolling deploy'])

K.lesson('limits', 'Say no early on a bad day', fill('''
<p>In front of a small ice cream shop stands a queue of two hundred people. There are two people inside who sell. If the last in the queue knew that it will take two hours, he would go home and come back tomorrow. An honest sign, "from here one hour", helps him. Without a sign he waits for fifty minutes, gives up, and is angry. The shop has sold exactly the same amount of ice cream.</p>
<p>A service on a bad day is this shop. More requests come in than it can handle. The queue cannot be seen from outside, and this makes it worse than at the shop. The visitor sees a page that does not load, presses the button again, and now stands in the queue twice.</p>
<h3>Why a queue turns into a collapse</h3>
<p>Take a search that needs 200 ms and of which four can run together. That makes 20 per second. If 25 come per second, 5 are left over in each second. After a minute 300 are waiting, and a new one has 15 seconds before it. But the visitors leave after 10. The service does not know this. It works on requests whose senders are long gone, and every answer it gives is too late. It is fully busy and helps nobody.</p>
[[viz]]
<p>In the first setting forty requests come together and everybody is let in. The first 20 answers are in time, and the other 20 are made for people who have left. With only 12 inside, all 12 are answered in time, and the other 28 hear no at once. The number of good answers is smaller here, because after these 12 nobody new came in. In real life new ones arrive all the time, and the free places go to people who are still waiting.</p>
<h3>Two layers and their order</h3>
<p>The crate <code>tower</code> has the parts. <code>GlobalConcurrencyLimitLayer</code> lets only a certain number of requests in at once. Alone it would let all others wait, and that is the invisible queue again. Before it stands <code>LoadShedLayer</code>. When the next layer has no place, it does not wait. It returns an error at once. And because Axum wants answers and no errors, <code>HandleErrorLayer</code> makes a 503 of it, with the header <code>Retry-After</code>. To let go of some requests in order to save the others is called <b>load shedding</b>.</p>
[[load]]
<p>Both routes do the same work with four places. On the open one all 40 get their answer, and the last one waited for two seconds. On the guarded one 12 were let in, 4 at work and 8 in line, and the slowest of them had its answer after about 600 ms. The other 28 knew after a few milliseconds that they should come back later. Forty is still harmless. With four hundred the open route would need twenty seconds and the guarded one still 600 ms.</p>
<h3>Which number is the right one</h3>
<p>Begin with a calculation. A visitor should wait at most 600 ms, and a search takes 200. So there may be two rounds in front of him. With 4 at work that makes 8 in line and 12 inside. This rule holds in general: places inside equal the requests per second you can handle, multiplied by the time that you allow. It is known as Little's law, and the queue chapter in System Design derives it.</p>
<p>Then measure. Send more and more load to a test server, with a tool such as <code>oha</code> or <code>k6</code>, and look for the point at which the answers per second no longer rise and only the time does. That is your limit. Set the number a little below.</p>
<p>The narrow place of our library is the pool with its connections. Its <code>acquire_timeout</code> is already a kind of load shedding. The layer in front of it saves the memory and the work before the query, and it makes the refusal quicker.</p>
<p>Count the refusals as a metric of their own. A few 503 in a wave are the limit doing its work. If they appear every day at noon, the service is too small for its visitors, and then it is time for a quicker query or for more servers.</p>
<h3>Protect the important things</h3>
<p>Not all requests are equal. A loan matters more than a search, and <code>/live</code> must always work, or the platform restarts a service that is merely busy. So put the limits on single routes or groups, as in the program, and not on everything. Give the search its own small number of places. Then a wave of searches cannot keep anybody from returning a book.</p>
<h3>All limits together</h3>
<p>In five chapters you have collected quite a number of limits. It is worth seeing them once side by side, because each guards something else.</p>
[[table]]
<p>The time limits must fit into each other. If the handler has 5 seconds and the client of the mail service 30, the inner limit never works. The inner ones have to be shorter than the outer ones. If a request has already used 4 of its 5 seconds, a call that may take 3 is pointless. Large systems pass the remaining time along, and Google describes this in its book on reliable services under the name of deadline propagation.</p>
<h3>And the other side</h3>
<p>If your service calls another one, you are the visitor in the queue. Then you have duties as well. Set a time limit for each call. Repeat only what may be repeated, with growing pauses, and at most two or three times. If each of three services in a row tries three times, the last one receives 27 requests in place of one. And when a service has failed ten times in a row, stop asking for some seconds. A part that does this is called a circuit breaker.</p>
<p>Many believe that more servers are the answer to load. They are, for tomorrow. New servers need minutes until they work, and the wave is here now. If the narrow place is the database, more servers even make it worse, since each brings its own pool along. A limit works from the first second.</p>
<p>An early no is a form of politeness. It leaves the visitor his time, and it leaves you the strength for those who are inside.</p>
''', viz=viz('axvshed'),
 load=serve('load', {'src/main.rs': LOAD}, [{'burst': 40, 'path': '/open'}, {'burst': 40, 'path': '/guarded'}], notes={'src/main.rs': {'places.acquire().await': 'Four at a time, the others wait here.', 'HandleErrorLayer::new(too_much)': 'Outermost: makes an answer of the error.', 'LoadShedLayer::new()': 'Does not wait for a free place.', 'GlobalConcurrencyLimitLayer::new(12)': 'One counter for all connections. The layer without the word global would count for each clone of the service.', '.route("/live"': 'Outside of the limit, so it always answers.'}}, title='Forty at once, with and without a limit'),
 table=table(['Limit', 'Guards against', 'Answer'], [['Size of the body, chapter 1', 'one huge request', '413'], ['Time per request, chapter 1', 'work that never ends', '504'], ['acquire_timeout of the pool, chapter 2', 'an empty pool', '503'], ['Attempts per name, chapter 3', 'guessing', '429'], ['Hashes at once, chapter 3', 'full processors and memory', '503'], ['Requests inside, this lesson', 'a queue that nobody sees', '503'], ['Time to stop, last lesson', 'a program that never leaves', 'none']])),
 kw=['load shedding', 'LoadShedLayer', 'GlobalConcurrencyLimitLayer', 'HandleErrorLayer', '503', 'Retry-After', 'overload', 'Little', 'deadline', 'circuit breaker', 'retry storm', 'load test'])

K.lesson('release', 'Build it small, ship it, and keep it fresh', fill('''
<p>A theatre company goes on tour. In the workshop at home there are saws, paint and half finished walls. Into the truck goes only what stands on the stage. Whoever takes the workshop along needs three trucks, and in each town somebody asks what the saw is for.</p>
<p>Your project folder is the workshop: source code, compiler, hundreds of crates, a gigabyte of intermediate results. The server needs one file. In this respect Rust is a grateful language, because the compiler puts everything into a single program that needs no runtime and no folder with packages. The truck of a theatre can turn around when something was forgotten, though. A program on the server has to be complete.</p>
<h3>Debug and release are two different programs</h3>
<p>All chapters used <code>cargo run</code>, which makes a <b>debug build</b>. It compiles quickly and hardly optimises. For the server there is <code>--release</code>. Here is the same small task in both: turn 100,000 books into JSON.</p>
[[speed]]
<p>More than ten times faster, for a word on the command line. Now and then somebody measures a debug build, is disappointed, and blames Rust. Never publish a number that did not come from a release build. There is a second difference. In a debug build a number that grows too large stops the program with a panic. In a release build it silently starts again from the bottom, unless you switch on <code>overflow-checks</code>.</p>
<h3>A smaller file</h3>
<p>The size of the program can be reduced further with some lines in the Cargo.toml. We measured the complete library, with logins, database and all.</p>
[[size]]
<p>The debug build is large because it contains the names and places of every function for the debugger. The release build is a small fraction of it. With the three lines of the profile it is halved once more. <code>lto</code> optimises across the borders of the crates and throws away what nobody uses. <code>codegen-units = 1</code> does without parallel work in favour of better results. <code>strip</code> removes the names. The price is a build that takes noticeably longer, so use this only where the finished program is made. If you want readable traces of a panic in production, leave the names in and do without <code>strip</code>.</p>
<h3>Into a container</h3>
<p>A <b>container image</b> is a package with the program and everything it needs, and it runs in the same way on each server. The file below builds it in two stages. The first has the compiler. The second begins almost empty and takes only the finished file.</p>
[[docker]]
<p>The odd line with <code>echo "fn main() {}"</code> is a trick for the cache. Docker keeps the result of each step as long as its input does not change. First only the list of crates is copied and compiled, with an empty program. As long as the list stays the same, the next build starts after it and needs a minute less.</p>
<p>The image of the second stage contains no shell and no package manager. That is small, and somebody who breaks in finds no tools. It runs as <code>nonroot</code>, a user without rights. The migrations are inside the program, since <code>sqlx::migrate!</code> has put them there while compiling. And the program must listen on <code>0.0.0.0</code>. With <code>127.0.0.1</code>, as in all our examples, only the container itself could reach it. This is the most frequent reason why a new container seems to be dead. Make the address part of your <code>Config</code>.</p>
<h3>The day of the release</h3>
<p>The order from the chapter on data now meets the polite stop. First the migrations that add something. Then the new version starts beside the old one, reports <code>/ready</code>, and gets visitors. Then the old one is asked to stop. The migrations that take something away come in a later release. If the new version misbehaves, you go back to the old image within a minute, and it still fits the tables, since nothing was taken away yet. Do not deploy what you cannot take back.</p>
<p>After the release look at the three numbers from the lesson on metrics for a quarter of an hour. Write the version of the program into the log at the start. Then you can say later since when something has been different.</p>
<p>A larger change can be hidden behind a switch. The code is on the server, but only the librarians see it, then one visitor in ten, then everybody. So the release of the program and the start of a feature become two different days. If something goes wrong, you turn the switch and need no new build.</p>
<h3>Keep it fresh</h3>
<p>A program that nobody touches still ages. Holes are found in its crates. <code>cargo audit</code> compares your <code>Cargo.lock</code> with the known ones, <code>cargo update</code> takes over the harmless new versions, and your tests say whether they really are harmless. Do this every week in small steps. After two years without updates it is a project of its own.</p>
<p>Axum has not reached 1.0, so a change of the second number may break things. When 0.8 came, the paths changed from <code>/books/:id</code> to <code>/books/{id}</code>. The old form compiles and panics at the start, so the first test that calls <code>app()</code> finds it. Such changes stand in the changelog with instructions. The changelog of the next version is already being written, and among other things it announces changes to nested routers with fallbacks and to <code>serve</code>. Read it before you raise the number, change one large crate at a time, and let the tests run after each.</p>
<p>Rust itself gets a new version every six weeks. Old code continues to compile. Fix the version in the CI and in the Dockerfile, as we did, and raise it on a quiet day.</p>
<h3>What you do not need yet</h3>
<p>For one service with a few thousand visitors, a single server with systemd, or one of the platforms that run a container for you, is enough. You do not need Kubernetes for a library. You do not need five services. What you need is what this part has built: a program that checks its settings, tells what it does, keeps its promises, stops politely, and knows how much it can carry.</p>
<p>The living room with the borrowed books was long ago. Now forty strangers can come at once, and you can sleep.</p>
''', speed=prog('speed', {'src/main.rs': SPEED}, ['cargo run -q', 'cargo run --release -q'], notes={'src/main.rs': {'serde_json::to_string(&books)': 'Only this line is measured.'}}, title='One word on the command line'),
 size=prog('size', REL, SIZE_CMDS, pg=True, only=[], timeout=3000, title='The size of the library') + show('Cargo.toml, the profile', TUNED.strip(), {2: 'Whole program optimisation. The build takes longer.', 4: 'Without names a panic report shows only addresses.'}, 'toml'),
 docker=show('Dockerfile', DOCKER.strip(), at(DOCKER.strip(), {'AS build': 'The workshop, with the compiler.', 'echo "fn main() {}"': 'Compiles only the crates. This step stays in the cache.', '--locked': 'Uses exactly the versions of Cargo.lock.', ':nonroot': 'The stage: no shell, no tools, no rights.', 'ENTRYPOINT ["/library"]': 'With brackets the program gets SIGTERM itself.'}), 'dockerfile')),
 kw=['release build', 'lto', 'codegen-units', 'strip', 'Docker', 'multi stage', 'distroless', '0.0.0.0', 'rollback', 'cargo audit', 'cargo update', 'axum 0.8 upgrade', 'changelog', 'overflow'])

K.lesson('levels', 'Practice: put your library on a server', fill('''
<p>The ladder goes from the first start to a team that is on call. The lab makes a complete service of your library. The Assignments tab holds three tasks for the browser.</p>
[[ladder]]
[[grow]]
[[lab]]
<h3>Two larger assignments</h3>
<p><b>Medium.</b> Let the queue send reminders. A task looks once an hour for loans that are overdue and writes one job for each. If two copies of the service do this at the same moment, there must still be only one reminder per loan and day. A hint: a table with <code>UNIQUE (loan_id, day)</code> and <code>ON CONFLICT DO NOTHING</code>.</p>
<p><b>Hard.</b> Prove that your releases are invisible. Write a small program that sends 20 requests per second and counts everything that is not a success. Run two copies of the library behind a proxy such as nginx or Caddy, which looks at <code>/ready</code>. Replace one after the other while the program is counting. Find the smallest pause in the polite stop with which the number stays at zero.</p>
''', ladder=ladder('<p>Settings from the environment, checked at the start. A release build, one file, on one server.</p>',
        '<p>JSON logs with a span per request, three numbers per route, a polite answer to SIGTERM.</p>',
        '<p>A queue in the database, limits with an early no, readiness apart from liveness, a small image without a shell.</p>',
        '<p>Traces across services, alarms on what visitors feel, load tests, releases that nobody notices, and a written review after each failure.</p>'),
 grow=grow('Config, logs, release build.', 'Metrics, jobs, clean stop.', 'Overload, traces, invisible releases.'),
 lab=lab('the library in production', '<ol><li>Put <code>Config</code> into the library and read the address and the port from it.</li><li>Add the layer for logs and the one for metrics. Send some requests and read <code>/metrics</code>.</li><li>Move the mail of the loan into the queue. Stop the program with <code>kill -9</code> while a job is running, start it again, and watch the job come back.</li><li>Build in the polite stop. Send a slow request and <code>kill -TERM</code>.</li><li>Put a limit on the search and send 100 requests with <code>xargs -P 100</code>.</li><li>Build the image with <code>docker build -t library .</code> and start it with <code>docker run -p 3000:3000 -e DATABASE_URL=...</code>.</li><li>Write one page: what does somebody do who is woken at night because of this service?</li></ol>')),
 kw=['beginner', 'expert', 'lab', 'assignments', 'runbook'])

K.lesson('recap', 'Chapter summary', fill('''
<p>The library is open. In five chapters it has learned to read requests, to remember, to recognise its members, to be tested, and now to live on a server. Little of the code is about books. Most of it is about strangers, failures and bad days, and this is what makes a service out of a program.</p>
[[recap]]
[[files]]
''', recap=recap([
    '<b>Settings</b>: one checked struct at the start, all problems reported at once, secrets in a type that prints stars.',
    '<b>Logs</b>: JSON lines inside spans. <code>traceparent</code> carries the trace to other services.',
    '<b>Metrics</b>: requests, errors and times per route pattern. Percentiles and not the mean. Few labels.',
    '<b>Jobs</b>: written in the same transaction, taken with <code>SKIP LOCKED</code>, repeated with growing pauses, dead after some attempts.',
    '<b>Stop</b>: not ready, a pause, no new connections, finish, leave. All within the patience of the platform.',
    '<b>Limits</b>: let in only as many as can be answered in time, and give the rest a 503 at once.',
    '<b>Release</b>: <code>--release</code>, a small image, migrations first, a way back.'],
    'The end of this part. From here the System Design course shows how many such services work together.'),
 files=files('Three tasks without crates: compute a percentile, plan the attempts of a job, and decide who is let in.')),
 kw=['summary', 'recap'])

K.quiz('e', 'When should a missing setting be noticed?', ['When the program starts', 'When the first visitor needs it', 'When the log is read', 'Never, a default is always fine'], 0, 'At the gate or in the air?', 'A start that fails is harmless, since the old version keeps running. Some settings have no sensible default, such as the address of the database.')
K.quiz('e', 'What is a span?', ['A piece of work with a beginning, an end and fields', 'A line of text in a file', 'A connection to the database', 'The time between two releases'], 0, 'More than a point in time.', 'A log line is a single moment. A span has a duration, and the lines written inside belong to it. Spans inside each other form a trace.')
K.quiz('e', 'What does p99 = 900 ms mean?', ['99 of 100 requests were not slower than 900 ms', 'The average is 900 ms', '99 requests took 900 ms', 'The slowest request took 900 ms'], 0, 'Sort them and count.', 'One of a hundred may have been slower still, so it is not the maximum. And it says nothing about the average.')
K.quiz('e', 'Which signal asks a program to stop and can be answered?', ['SIGTERM', 'SIGKILL', 'SIGSTOP', '503'], 0, 'The polite one.', 'SIGKILL ends the program at once, and nothing in it can react. 503 is an answer to a visitor and no signal.')
K.quiz('m', 'Why is the route pattern and not the address used as a label of a metric?', ['Each different value makes a new row, and addresses contain ids', 'The address is secret', 'The pattern is shorter to print', 'Prometheus cannot read slashes'], 0, 'How many books are there?', 'A million books would make a million rows for each status and each bucket. What has an id belongs into the log.')
K.quiz('m', 'A handler sends the mail with tokio::spawn. What happens to the mail when the program is restarted?', ['It is lost, if it was not sent yet', 'It is sent after the restart', 'PostgreSQL sends it', 'The visitor gets an error'], 0, 'Where does a task live?', 'A task lives in the memory of the program. The visitor already has his answer, so nobody notices. A row in a table survives.')
K.quiz('m', 'What does SKIP LOCKED do?', ['It passes over rows that another transaction has locked', 'It removes the locks of others', 'It waits until the lock is free', 'It reads rows without a transaction'], 0, 'Two cooks at one board.', 'Without it the second worker would wait for the first one, and two workers would be no faster than one.')
K.quiz('m', 'Why does the program wait for some seconds between "not ready" and closing the door?', ['The load balancer still sends visitors until it has noticed', 'The database needs time to save', 'SIGTERM demands it', 'So that the log can be written'], 0, 'Who does not know yet?', 'It asks for /ready only every few seconds. If the door closes at once, everybody who arrives in this gap gets an error.')
K.quiz('h', 'A job sends a mail, and the program dies before the commit. What happens?', ['The job runs again, and the mail may arrive twice', 'The mail is called back', 'The job is lost', 'The job is dead'], 0, 'The provider knows nothing of our transaction.', 'A rollback cannot undo what happened outside of the database. So give the message a number that the provider can recognise.')
K.quiz('h', 'The concurrency limit is there, but LoadShedLayer is missing. What do requests over the limit do?', ['They wait, without an upper bound', 'They get 503', 'They get 429', 'They are let in all the same'], 0, 'Which layer says no?', 'The limit alone makes an invisible queue. Only the shedding layer turns "no place" into an immediate answer.')
K.quiz('h', 'The liveness address checks the database. The database is slow for a minute. What may happen?', ['The platform restarts all copies of the service', 'Nothing, the check is only for information', 'The database is restarted', 'The load balancer adds new servers'], 0, 'What does the platform do with a dead program?', 'All copies look dead at the same time, and a restart does not make the database faster. Liveness asks about the program alone.')
K.quiz('x', 'Interview: the service works at its limit and all answers are late. What do you do first?', ['Let in fewer requests and refuse the rest at once', 'Raise all time limits', 'Let the clients repeat faster', 'Make the pool ten times larger'], 0, 'Who is still waiting for the answers?', 'Longer limits and more repetitions make the queue longer. A larger pool moves the crowd to the database. First bring the waiting below the patience of the visitors, then look for the cause.')
spread(K)

K.calc('e', '95 requests take 20 ms and 5 take 900 ms. What is the mean in ms?', '64', 'Add everything, then divide.', ['95 × 20 = 1900.', '5 × 900 = 4500.', eq('(1900 + 4500) / 100 = 64')], check=64)
K.calc('e', 'A job waits 1 minute after the first failure, then doubles. How many minutes after the first attempt is the fourth attempt, if the attempts take no time?', '7', 'Add the pauses.', ['The pauses are 1, 2 and 4 minutes.', 'The fourth attempt comes after three pauses.', eq('1 + 2 + 4 = 7')], check=7)
K.calc('m', 'A request needs 200 ms, and 4 run at the same time. A visitor shall wait at most 800 ms in all. How many requests may be inside?', '16', 'How many rounds fit?', ['800 / 200 = 4 rounds.', 'Each round has 4 places.', eq('4 × 4 = 16')], check=16)
K.calc('m', 'A log line has 200 bytes, and 1,000 are written per second. How many MB is that per hour? Take 1 MB as 1,000,000 bytes.', '720', 'One second first.', ['200 × 1000 = 200000 bytes per second.', 'An hour has 3600 seconds.', eq('200000 × 3600 / 1000000 = 720')], check=720)
K.calc('h', 'Labels: 4 methods, 20 routes, 5 statuses. How many rows can the counter have at most?', '400', 'Every combination.', ['4 × 20 = 80.', 'Each of these with 5 statuses.', eq('80 × 5 = 400')], check=400)
K.calc('h', 'Service A calls B, B calls C. A and B each try 3 times when a call fails. C is down. How many requests does C get for one visitor?', '9', 'Multiply along the chain.', ['A calls B 3 times.', 'Each time B calls C 3 times.', eq('3 × 3 = 9')], check=9)

K.assign('percentile', 'e', 'A percentile',
         '<p>Write <code>percentile(times: &amp;[u64], p: usize) -&gt; Option&lt;u64&gt;</code>. Sort the times. For n values take the one at place n × p / 100, rounded up, where the first place is 1. For p = 0 take the first. An empty list gives None. p is at most 100.</p>',
         '''
fn percentile(times: &[u64], p: usize) -> Option<u64> {
    todo!()
}
''', [('percentile(&[30, 10, 20, 40], 50)', 'Some(20)'), ('percentile(&[30, 10, 20, 40], 99)', 'Some(40)'), ('percentile(&[], 50)', 'None'), ('percentile(&[7], 0)', 'Some(7)'), ('percentile(&[5, 1, 4, 2, 3], 90)', 'Some(5)')],
         '''
fn percentile(times: &[u64], p: usize) -> Option<u64> {
    let mut v = times.to_vec();
    v.sort_unstable();
    let place = (v.len() * p).div_ceil(100).max(1);
    v.get(place - 1).copied()
}
''', 'div_ceil rounds up. get returns None for an empty list.', '<p>Prometheus cannot do it this way, because it has only buckets. It estimates the value inside a bucket, so the borders of your buckets decide how good the estimate is.</p>')
K.assign('jobplan', 'm', 'When is a job tried again',
         '<p>Write <code>next(attempts: u32, now: u64, base: u64, cap: u64, max: u32) -&gt; Option&lt;u64&gt;</code>. A job has just failed for the <code>attempts</code>-th time, at second <code>now</code>. If attempts is at least max, it is dead: return None. Otherwise return the second of the next attempt. The pause is <code>base</code> after the first failure and doubles with each further one, but it is never longer than <code>cap</code>. Large values must not overflow.</p>',
         '''
fn next(attempts: u32, now: u64, base: u64, cap: u64, max: u32) -> Option<u64> {
    todo!()
}
''', [('next(1, 100, 60, 3600, 5)', 'Some(160)'), ('next(3, 0, 60, 3600, 5)', 'Some(240)'), ('next(5, 0, 60, 3600, 5)', 'None'), ('next(9, 0, 60, 3600, 20)', 'Some(3600)'), ('next(90, 10, 60, 3600, 100)', 'Some(3610)')],
         '''
fn next(attempts: u32, now: u64, base: u64, cap: u64, max: u32) -> Option<u64> {
    if attempts >= max {
        return None;
    }
    let factor = 2u64.checked_pow(attempts.saturating_sub(1)).unwrap_or(u64::MAX);
    Some(now + base.saturating_mul(factor).min(cap))
}
''', 'checked_pow and saturating_mul keep large numbers in check, and min applies the cap.', '<p>Without the cap a job that has failed twenty times would come back after about a year.</p>')
K.assign('shed', 'h', 'Who is let in',
         '<p>Each request arrives at a given millisecond and needs <code>work</code> ms. <code>places</code> requests run at the same time, others wait in line, and at most <code>inside</code> may be there in all, at work or waiting. A request that finds the house full is refused at once. Somebody who finishes at a moment makes room for an arrival at the same moment. Write <code>serve(arrivals: &amp;[u64], work: u64, places: usize, inside: usize) -&gt; Vec&lt;Option&lt;u64&gt;&gt;</code>: the moment at which each request is finished, or None. The arrivals are in rising order.</p>',
         '''
fn serve(arrivals: &[u64], work: u64, places: usize, inside: usize) -> Vec<Option<u64>> {
    todo!()
}
''', [('serve(&[0, 0, 0, 0], 200, 1, 3)', '[Some(200), Some(400), Some(600), None]'), ('serve(&[0, 0, 0], 200, 2, 10)', '[Some(200), Some(200), Some(400)]'), ('serve(&[0, 10, 200], 200, 1, 1)', '[Some(200), None, Some(400)]'),
      ('serve(&[], 200, 1, 1)', '[]'), ('serve(&[0, 500], 200, 1, 5)', '[Some(200), Some(700)]')],
         '''
fn serve(arrivals: &[u64], work: u64, places: usize, inside: usize) -> Vec<Option<u64>> {
    let mut ends: Vec<u64> = Vec::new(); // of all that were let in, in rising order
    arrivals
        .iter()
        .map(|&t| {
            let here = ends.iter().filter(|&&e| e > t).count();
            if here >= inside {
                return None;
            }
            // the place that becomes free when all but places - 1 of them are done
            let start = if here < places { t } else { ends[ends.len() - places] };
            ends.push(start + work);
            Some(start + work)
        })
        .collect()
}
''', 'Keep the end times. They are in rising order, because all requests need the same time.', '<p>Play with the numbers. A larger house does not make anybody faster. It only lets more people wait.</p>')

K.must('Settings', 'A Config struct from the environment, all errors collected, exit code 1. A Secret type whose Debug prints stars.')
K.must('Logs and traces', 'tracing with JSON, one span per request, instrument, RUST_LOG. traceparent and OpenTelemetry across services. No secrets.')
K.must('Metrics', 'Counter, gauge, histogram with MatchedPath as the label. p99, few labels, alarms on what visitors feel.')
K.must('Jobs', 'INSERT in the same transaction, FOR UPDATE SKIP LOCKED, growing pauses, dead after n attempts, safe to run twice.')
K.must('Stop', 'SIGTERM, /ready gives 503, pause, with_graceful_shutdown, CancellationToken, TaskTracker, a time limit around it.')
K.must('Overload and release', 'HandleErrorLayer, LoadShedLayer, GlobalConcurrencyLimitLayer. --release, lto, a two stage image, 0.0.0.0, migrations first.')

T = K.topic(
    slug='rs-axum-ship', topic='rs-axum-ship', step=(2, 'Prove it and ship it', 'rs-ax2', 'Tests that find real mistakes, and everything a service needs on a server.', 'Advanced'),
    title='Axum on a server: settings, logs, metrics, jobs, a clean stop and limits', short='Shipping Axum', badge='A.5', minutes=100,
    lead='The library moves to a server. Check the settings before the doors open, write logs that can be searched, count what matters, put slow work into a queue, stop without dropping anybody, refuse early on a bad day, and ship one small file. Every run on this page is real.',
    desc='Axum in production: configuration from environment, Secret type, tracing JSON logs, spans, OpenTelemetry, traceparent, Prometheus metrics, MatchedPath, percentiles, cardinality, job queue with PostgreSQL SKIP LOCKED, outbox, retries, graceful shutdown, SIGTERM, readiness, liveness, CancellationToken, TaskTracker, load shedding, GlobalConcurrencyLimitLayer, release profile, lto, strip, Dockerfile distroless, upgrading axum 0.7 to 0.8, Knight Capital, Slack outage',
    summary='Settings, logs, traces, metrics, a job queue, graceful shutdown, load shedding and the release build.',
    keywords=['production', 'tracing', 'metrics', 'job queue', 'graceful shutdown', 'load shedding', 'Docker'],
    recap='<p>Check at the start, tell what you do, keep promises in a table, leave politely, refuse early, and ship one file that you can take back.</p>',
    added='2026-12-26')
