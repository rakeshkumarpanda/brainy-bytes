# Axum in production A.4: tests. Checked against tower 0.5.3 ServiceExt::oneshot, http-body-util 0.1.5, sqlx 0.9.1
# (#[sqlx::test]: a new database per test, migrations, fixtures, dropped when green), tokio 1.55 test-util (start_paused,
# advance, auto-advance when all tasks are idle) and axum 0.8.9 (MockConnectInfo). Story: Google Testing Blog, 27 May 2016.
# The workflow file for GitHub is shown and was not run here. All test output comes from real runs.
from cvkit import ladder, viz, eq
from coreaikit import recap
from pykit import grow
from rskit import RKit, chapter, files, show, lab, see
from axumkit import prog, story, fill, spread, at
from axumlib import ERR, FULL_MAIN, LIMIT, LOANS, MEMBER, MIG, PASSWORD, SESSION

chapter('rs-axum-test')
K = RKit()

TINY_LIB = '''
use std::{collections::HashMap, sync::{Arc, Mutex}};

use axum::{Json, Router, extract::{Path, State}, http::StatusCode, routing::{get, post}};
use serde::Deserialize;
use serde_json::{Value, json};

pub type Shelf = Arc<Mutex<HashMap<u32, u32>>>; // book id -> copies

#[derive(Deserialize)]
struct NewLoan {
    member: String,
    days: u32,
}

async fn book(State(shelf): State<Shelf>, Path(id): Path<u32>) -> Result<Json<Value>, StatusCode> {
    let copies = shelf.lock().unwrap().get(&id).copied().ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({ "id": id, "copies": copies })))
}

async fn lend(State(shelf): State<Shelf>, Path(id): Path<u32>, Json(l): Json<NewLoan>) -> Result<(StatusCode, Json<Value>), StatusCode> {
    if l.days == 0 || l.days > 28 {
        return Err(StatusCode::UNPROCESSABLE_ENTITY);
    }
    let mut shelf = shelf.lock().unwrap();
    let copies = shelf.get_mut(&id).ok_or(StatusCode::NOT_FOUND)?;
    *copies = copies.checked_sub(1).ok_or(StatusCode::CONFLICT)?;
    Ok((StatusCode::CREATED, Json(json!({ "member": l.member, "left": *copies }))))
}

/// The whole service, without a port. main.rs and the tests both start here.
pub fn app(shelf: Shelf) -> Router {
    Router::new()
        .route("/books/{id}", get(book))
        .route("/books/{id}/loans", post(lend))
        .with_state(shelf)
}
'''

TINY_MAIN = '''
use library::{Shelf, app};

#[tokio::main]
async fn main() {
    let shelf = Shelf::default();
    shelf.lock().unwrap().insert(1, 3);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await.unwrap();
    axum::serve(listener, app(shelf)).await.unwrap();
}
'''

COMMON = '''
#![allow(dead_code)] // not every test file uses every helper
use axum::{Router, body::Body, http::{HeaderMap, Request, StatusCode, header}};
use http_body_util::BodyExt;
use serde_json::Value;
use tower::ServiceExt; // brings oneshot

pub struct Reply {
    pub status: StatusCode,
    pub headers: HeaderMap,
    pub json: Value, // Null when the body is not JSON
}

/// Sends one request straight into the router. No port, no network.
pub async fn send(app: &Router, method: &str, path: &str, cookie: &str, body: Option<Value>) -> Reply {
    let mut req = Request::builder().method(method).uri(path).header(header::COOKIE, cookie);
    let body = match body {
        None => Body::empty(),
        Some(json) => {
            req = req.header(header::CONTENT_TYPE, "application/json");
            Body::from(json.to_string())
        }
    };
    let res = app.clone().oneshot(req.body(body).unwrap()).await.unwrap();
    let (status, headers) = (res.status(), res.headers().clone());
    let bytes = res.into_body().collect().await.unwrap().to_bytes();
    Reply { status, headers, json: serde_json::from_slice(&bytes).unwrap_or_default() }
}

pub async fn get(app: &Router, path: &str) -> Reply {
    send(app, "GET", path, "", None).await
}

pub async fn post(app: &Router, path: &str, body: Value) -> Reply {
    send(app, "POST", path, "", Some(body)).await
}
'''

TINY_TEST = '''
mod common;

use axum::http::StatusCode;
use common::{get, post};
use library::{Shelf, app};
use serde_json::json;

fn shelf(copies: u32) -> Shelf {
    let shelf = Shelf::default();
    shelf.lock().unwrap().insert(1, copies);
    shelf
}

#[tokio::test]
async fn a_loan_takes_one_copy() {
    let app = app(shelf(3));
    let r = post(&app, "/books/1/loans", json!({ "member": "asha", "days": 14 })).await;
    assert_eq!(r.status, StatusCode::CREATED);
    assert_eq!(r.json, json!({ "member": "asha", "left": 2 }));
    assert_eq!(get(&app, "/books/1").await.json["copies"], 2);
}

#[tokio::test]
async fn the_last_copy_is_lent_only_once() {
    let app = app(shelf(1));
    let loan = json!({ "member": "asha", "days": 14 });
    assert_eq!(post(&app, "/books/1/loans", loan.clone()).await.status, StatusCode::CREATED);
    assert_eq!(post(&app, "/books/1/loans", loan).await.status, StatusCode::CONFLICT);
}

#[tokio::test]
async fn an_unknown_book_is_404() {
    assert_eq!(get(&app(shelf(1)), "/books/99").await.status, StatusCode::NOT_FOUND);
}
'''

CASES_TEST = '''
mod common;

use common::post;
use library::{Shelf, app};
use serde_json::{Value, json};

#[tokio::test]
async fn which_loans_are_accepted() {
    let shelf = Shelf::default();
    shelf.lock().unwrap().insert(1, 100);
    let app = app(shelf);

    let cases: [(&str, Value, u16); 9] = [
        ("one day",       json!({ "member": "asha", "days": 1 }),   201),
        ("the longest",   json!({ "member": "asha", "days": 28 }),  201),
        ("one too many",  json!({ "member": "asha", "days": 29 }),  422),
        ("zero days",     json!({ "member": "asha", "days": 0 }),   422),
        ("minus one",     json!({ "member": "asha", "days": -1 }),  422),
        ("days as text",  json!({ "member": "asha", "days": "7" }), 422),
        ("no days",       json!({ "member": "asha" }),              422),
        ("empty name",    json!({ "member": "", "days": 7 }),       422),
        ("only spaces",   json!({ "member": "  ", "days": 7 }),     422),
    ];

    let mut wrong = vec![];
    for (name, body, want) in cases {
        let got = post(&app, "/books/1/loans", body).await.status.as_u16();
        if got != want {
            wrong.push(format!("{name}: wanted {want}, got {got}"));
        }
    }
    assert!(wrong.is_empty(), "\\n{}", wrong.join("\\n"));
}
'''
CASES_FIXED = TINY_LIB.replace('if l.days == 0 || l.days > 28 {', 'if !(1..=28).contains(&l.days) || l.member.trim().is_empty() {')

MAIL_LIB = '''
use std::{future::Future, time::Duration};

use axum::{Json, Router, extract::State, http::StatusCode, routing::post};
use serde::Deserialize;
use serde_json::{Value, json};
use tokio::time::timeout;

#[derive(Debug)]
pub struct MailError;

/// What the service needs from a mail provider. Nothing more.
pub trait Mailer: Clone + Send + Sync + 'static {
    fn send(&self, to: &str, text: &str) -> impl Future<Output = Result<(), MailError>> + Send;
}

#[derive(Deserialize)]
struct Overdue {
    member: String,
    title: String,
    days: u32,
}

async fn remind<M: Mailer>(State(mail): State<M>, Json(o): Json<Overdue>) -> (StatusCode, Json<Value>) {
    if o.days == 0 {
        return (StatusCode::OK, Json(json!({ "sent": false }))); // not late, no mail
    }
    let text = format!("{} was due {} day(s) ago. Please bring it back.", o.title, o.days);
    match timeout(Duration::from_secs(3), mail.send(&o.member, &text)).await {
        Ok(Ok(())) => (StatusCode::OK, Json(json!({ "sent": true }))),
        Ok(Err(MailError)) | Err(_) => (StatusCode::BAD_GATEWAY, Json(json!({ "error": "the mail service does not answer" }))),
    }
}

pub fn app<M: Mailer>(mail: M) -> Router {
    Router::new().route("/reminders", post(remind::<M>)).with_state(mail)
}
'''

MAIL_TEST = '''
mod common;

use std::{sync::{Arc, Mutex}, time::Duration};

use common::post;
use library::{MailError, Mailer, app};
use serde_json::json;

/// Sends nothing. Writes down what it was asked to send, and can be told to fail.
#[derive(Clone, Default)]
struct FakeMail {
    sent: Arc<Mutex<Vec<(String, String)>>>,
    broken: bool,
    slow: bool,
}

impl Mailer for FakeMail {
    async fn send(&self, to: &str, text: &str) -> Result<(), MailError> {
        if self.slow {
            tokio::time::sleep(Duration::from_secs(60)).await;
        }
        if self.broken {
            return Err(MailError);
        }
        self.sent.lock().unwrap().push((to.into(), text.into()));
        Ok(())
    }
}

#[tokio::test]
async fn a_late_book_gets_one_mail() {
    let mail = FakeMail::default();
    let r = post(&app(mail.clone()), "/reminders", json!({ "member": "asha", "title": "Dune", "days": 3 })).await;
    assert_eq!((r.status.as_u16(), &r.json["sent"]), (200, &json!(true)));
    let sent = mail.sent.lock().unwrap();
    assert_eq!(sent.len(), 1);
    assert_eq!(sent[0].0, "asha");
    assert!(sent[0].1.contains("Dune") && sent[0].1.contains("3 day"), "{}", sent[0].1);
}

#[tokio::test]
async fn a_book_in_time_gets_no_mail() {
    let mail = FakeMail::default();
    post(&app(mail.clone()), "/reminders", json!({ "member": "asha", "title": "Dune", "days": 0 })).await;
    assert!(mail.sent.lock().unwrap().is_empty());
}

#[tokio::test]
async fn a_broken_mail_service_is_502() {
    let mail = FakeMail { broken: true, ..Default::default() };
    let r = post(&app(mail), "/reminders", json!({ "member": "asha", "title": "Dune", "days": 3 })).await;
    assert_eq!(r.status, 502);
}

#[tokio::test(start_paused = true)] // sixty seconds pass in an instant
async fn a_mail_service_that_hangs_is_502_after_3_seconds() {
    let start = tokio::time::Instant::now();
    let mail = FakeMail { slow: true, ..Default::default() };
    let r = post(&app(mail), "/reminders", json!({ "member": "asha", "title": "Dune", "days": 3 })).await;
    assert_eq!(r.status, 502);
    assert_eq!(start.elapsed().as_secs(), 3);
}
'''

FULL_LIB = FULL_MAIN.split('#[tokio::main]')[0].replace('mod session;', 'mod session;\n').replace('#[derive(Clone, FromRef)]\nstruct App', '#[derive(Clone, FromRef)]\npub struct App') + '''/// The whole service. The caller brings the database.
pub fn app(db: PgPool) -> Router {
    Router::new()
        .route("/members", post(register))
        .route("/login", post(login))
        .route("/logout", post(logout))
        .route("/me", get(me))
        .route("/books", post(loans::add_book))
        .route("/books/{id}/loans", post(loans::lend))
        .route("/loans/{id}", get(loans::one))
        .layer(CsrfLayer::new())
        .with_state(App { db, passwords: Passwords::new(2), limiter: Limiter::default() })
}
'''
FULL_LIB = FULL_LIB.replace('mod error;', 'mod error;', 1)
LIB_MAIN = '''
use sqlx::PgPool;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt().without_time().with_target(false).init();
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await?;
    axum::serve(listener, library::app(db)).await?;
    Ok(())
}
'''

FIXTURE = '''
INSERT INTO books (title, copies) VALUES ('Dune', 1), ('Emma', 5);
-- the password of all three is "correct horse battery"
INSERT INTO members (name, password, role) VALUES
    ('asha',  '%(h)s', 'member'),
    ('ravi',  '%(h)s', 'member'),
    ('meera', '%(h)s', 'librarian');
'''

DB_TEST = '''
mod common;

use axum::{Router, http::header::SET_COOKIE};
use common::{Reply, post, send};
use library::app;
use serde_json::json;
use sqlx::PgPool;

/// Logs in through the front door and gives back the cookie.
async fn login(app: &Router, name: &str) -> String {
    let r = post(app, "/login", json!({ "name": name, "password": "correct horse battery" })).await;
    assert_eq!(r.status, 204, "login of {name}");
    r.headers[SET_COOKIE].to_str().unwrap().split(';').next().unwrap().to_string()
}

async fn lend(app: &Router, cookie: &str, book: i64) -> Reply {
    send(app, "POST", &format!("/books/{book}/loans"), cookie, None).await
}

#[sqlx::test(fixtures("library"))]
async fn a_loan_changes_both_tables(db: PgPool) {
    let app = app(db.clone());
    let asha = login(&app, "asha").await;
    assert_eq!(lend(&app, &asha, 1).await.status, 201);

    let copies: i32 = sqlx::query_scalar("SELECT copies FROM books WHERE id = 1").fetch_one(&db).await.unwrap();
    let who: Vec<String> = sqlx::query_scalar("SELECT member FROM loans").fetch_all(&db).await.unwrap();
    assert_eq!((copies, who), (0, vec!["asha".to_string()]));
}

#[sqlx::test(fixtures("library"))]
async fn a_loan_of_somebody_else_is_404(db: PgPool) {
    let app = app(db);
    let (asha, ravi, meera) = (login(&app, "asha").await, login(&app, "ravi").await, login(&app, "meera").await);
    lend(&app, &asha, 1).await;
    for (who, cookie, want) in [("nobody", "", 401), ("asha", &*asha, 200), ("ravi", &*ravi, 404), ("meera", &*meera, 200)] {
        assert_eq!(send(&app, "GET", "/loans/1", cookie, None).await.status, want, "{who}");
    }
}

#[sqlx::test(fixtures("library"))]
async fn after_logout_the_old_cookie_is_worthless(db: PgPool) {
    let app = app(db);
    let asha = login(&app, "asha").await;
    assert_eq!(send(&app, "GET", "/me", &asha, None).await.status, 200);
    assert_eq!(send(&app, "POST", "/logout", &asha, None).await.status, 204);
    assert_eq!(send(&app, "GET", "/me", &asha, None).await.status, 401);
}

#[sqlx::test(fixtures("library"))]
async fn twenty_people_and_five_copies(db: PgPool) {
    let app = app(db.clone());
    let asha = login(&app, "asha").await;
    let tasks: Vec<_> = (0..20)
        .map(|_| {
            let (app, asha) = (app.clone(), asha.clone());
            tokio::spawn(async move { lend(&app, &asha, 2).await.status.as_u16() })
        })
        .collect();
    let mut codes = vec![];
    for t in tasks {
        codes.push(t.await.unwrap());
    }
    assert_eq!(codes.iter().filter(|c| **c == 201).count(), 5);
    assert_eq!(codes.iter().filter(|c| **c == 409).count(), 15);
    let n: i64 = sqlx::query_scalar("SELECT count(*) FROM loans").fetch_one(&db).await.unwrap();
    assert_eq!(n, 5);
}
'''

TIME_LIB = '''
use std::{collections::HashMap, sync::{Arc, Mutex}, time::Duration};

use tokio::time::Instant; // follows the clock of Tokio, which a test can stop

#[derive(Clone, Default)]
pub struct Limiter(Arc<Mutex<HashMap<String, (u32, Instant)>>>);

impl Limiter {
    /// At most 5 attempts per minute. Err holds the seconds to wait.
    pub fn take(&self, name: &str) -> Result<(), u64> {
        let (now, window) = (Instant::now(), Duration::from_secs(60));
        let mut map = self.0.lock().unwrap();
        map.retain(|_, (_, start)| now - *start < window);
        let (tries, start) = map.entry(name.to_lowercase()).or_insert((0, now));
        if *tries >= 5 {
            return Err((window - (now - *start)).as_secs());
        }
        *tries += 1;
        Ok(())
    }
}

/// Calls f until it works. Waits 1, 2, 4 seconds in between, and gives up after the fourth attempt.
pub async fn retry<T, E>(mut f: impl AsyncFnMut() -> Result<T, E>) -> Result<T, E> {
    let mut pause = Duration::from_secs(1);
    for _ in 0..3 {
        if let Ok(v) = f().await {
            return Ok(v);
        }
        tokio::time::sleep(pause).await;
        pause *= 2;
    }
    f().await
}
'''

TIME_TEST = '''
use std::time::Duration;

use library::{Limiter, retry};
use tokio::time::{Instant, advance};

#[tokio::test(start_paused = true)]
async fn the_sixth_attempt_waits_for_the_next_minute() {
    let l = Limiter::default();
    for _ in 0..5 {
        assert_eq!(l.take("asha"), Ok(()));
    }
    assert_eq!(l.take("Asha"), Err(60));
    assert_eq!(l.take("ravi"), Ok(()));

    advance(Duration::from_secs(59)).await;
    assert_eq!(l.take("asha"), Err(1));
    advance(Duration::from_secs(1)).await;
    assert_eq!(l.take("asha"), Ok(()));
}

#[tokio::test(start_paused = true)]
async fn retry_waits_1_2_and_4_seconds() {
    let (start, mut calls) = (Instant::now(), vec![]);
    let r: Result<(), &str> = retry(async || {
        calls.push(start.elapsed().as_secs());
        Err("down")
    })
    .await;
    assert_eq!(r, Err("down"));
    assert_eq!(calls, [0, 1, 3, 7]);
}

#[tokio::test(start_paused = true)]
async fn retry_stops_at_the_first_success() {
    let mut calls = 0;
    let r: Result<i32, ()> = retry(async || {
        calls += 1;
        if calls == 3 { Ok(calls) } else { Err(()) }
    })
    .await;
    assert_eq!(r, Ok(3));
}
'''

CI = '''
name: test
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-24.04
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: postgres
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready --health-interval 2s
          --health-timeout 5s --health-retries 15
    env:
      DATABASE_URL: postgres://postgres:postgres@localhost:5432/postgres
      SQLX_OFFLINE: "true"
    steps:
      - uses: actions/checkout@v4
      - run: rustup toolchain install 1.101.0 --profile minimal --component clippy,rustfmt && rustup default 1.101.0
      - uses: Swatinem/rust-cache@v2
      - run: cargo fmt --check
      - run: cargo clippy --all-targets -- -D warnings
      - run: cargo test
'''

HP = '$argon2id$v=19$m=19456,t=2,p=1$q/BMjGk0TAEYRZ8IHa743w$9VZ8rqQGo5kyOYzi939vxoqEQ9ybgHZl6Y8y4SQSzmY'
NO_OWNER = LOANS.replace("WHERE l.id = $1 AND (l.member = $2 OR $3)\",\n        id, me.name, staff", "WHERE l.id = $1\",\n        id").replace('    let staff = me.role == "librarian";\n', '').replace('one(me: Member', 'one(_me: Member')
TWO_STEPS = LOANS.replace('''    let n = sqlx::query!("UPDATE books SET copies = copies - 1 WHERE id = $1 AND copies > 0", book).execute(&mut *tx).await?;
    if n.rows_affected() == 0 {
        return Err(AppError::Conflict("no copy is free"));
    }
''', '''    let copies = sqlx::query_scalar!("SELECT copies FROM books WHERE id = $1", book).fetch_one(&mut *tx).await?;
    if copies == 0 {
        return Err(AppError::Conflict("no copy is free"));
    }
    sqlx::query!("UPDATE books SET copies = $1 WHERE id = $2", copies - 1, book).execute(&mut *tx).await?;
''')
assert NO_OWNER != LOANS and TWO_STEPS != LOANS and 'staff' not in NO_OWNER

SF = {'src/error.rs': ERR, 'src/password.rs': PASSWORD, 'src/session.rs': SESSION, 'src/member.rs': MEMBER, 'src/limit.rs': LIMIT}


def DBF(loans=LOANS):
    return dict(MIG, **{'src/lib.rs': FULL_LIB, 'src/main.rs': LIB_MAIN}, **SF, **{
        'src/loans.rs': loans, 'tests/library.rs': DB_TEST, 'tests/fixtures/library.sql': FIXTURE % {'h': HP}, 'tests/common/mod.rs': COMMON})


K.lesson('why', 'Which test sees which mistake', fill('''
<p>A piano is tuned before a concert. The tuner strikes one key, listens, and turns a pin. He does this with all 88 keys, and it takes him an hour. Then the pianist sits down and plays a piece, because a piano can have 88 correct strings and a pedal that squeaks. Nobody would try to find a wrong string by listening to a whole sonata. And nobody would sell tickets after hearing only single notes.</p>
<p>A test is a small program that uses your program and compares the result with what you expected. Tests come in sizes, like the single key and the sonata. The comparison goes far, with one exception. A piano goes out of tune by itself. A program changes only when somebody changes it, and this is good news. It means that a test which was green yesterday and is red today points at something that was done since yesterday.</p>
<h3>What you did by hand until now</h3>
<p>In the last three chapters you started the server and sent requests with curl. You read the answers and nodded. That was a test, and it had two weaknesses. You will not do it again after each small change. And you check what you have just built, not what you built three weeks ago. The mistake that hurts most is the one in an old corner, made by a change that had nothing to do with it.</p>
<p>So the hand is replaced by a command. <code>cargo test</code> runs all tests in a few seconds, and it never gets bored. The price is that somebody has to write them, and that they must be changed when the program changes on purpose. A test that costs more than it finds should be deleted. This chapter is about getting much for little.</p>
<h3>Four sizes</h3>
<p>The smallest test calls one function. <code>fine(3)</code> should be 60. It takes a thousandth of a second and tells you exactly which function is wrong. It cannot see whether the function is ever called.</p>
<p>The next size sends a request into the router, without a network. Path, layers, extractors, handler and error answers all take part. For Axum this is the best size of all, and most of our tests will be of this kind. The third size adds a real database, since much of our logic lives in SQL. The fourth uses the whole system as a visitor does, with the port, the proxy and the browser.</p>
[[viz]]
<p>Try the mistake in the query and begin with the smallest test. The first two are green, and they cannot help it. They never touch the query. The third turns red. Then take the mistake in the calculation and start at the other end. The largest test finds it as well. But it needed nine seconds, and it only says that the page with the fines looks wrong. Now you have to search.</p>
<p>From this follows the rule for choosing. Take the smallest test that can see the mistake at all. For a calculation with many cases that is a function. For a status code it is the router. For a condition in SQL it must be the database, and a test with an imitation of the database would be a waste of time.</p>
<h3>How many of each</h3>
<p>You may have seen the picture of the pyramid, with many small tests at the bottom and few large ones at the top. It comes from a time in which each test with a database took seconds. With sqlx and PostgreSQL such a test takes some tens of milliseconds, as you will see. For a service that is mostly SQL with a thin layer around it, many tests of the third size are the right choice. Do not follow a shape. Ask of each test what it can see and what it costs.</p>
<p>Of the fourth size keep a handful: a login, a loan, a return. They answer whether the parts are plugged together. If you have hundreds of them, each change breaks thirty, nobody knows why, and after a while red is taken for normal.</p>
<h3>What makes a test good</h3>
<p>Three qualities matter more than the size. It must fail when the thing is broken. That sounds silly, but many tests do not, and the last lesson shows how to find them. It must not fail when nothing is broken, since each false alarm costs trust. And when it fails, its message should tell you what is wrong without a debugger.</p>
[[story]]
<p>Take the last number seriously. When five of six alarms are false, people stop running to the window. A test that sometimes fails without a reason is called <b>flaky</b>. The usual causes are real clocks, shared data and a fixed port, and the next lessons remove all three.</p>
<h3>Test behaviour, not the inside</h3>
<p>A test could check that <code>lend</code> calls the function <code>take_copy</code> once and then <code>write_loan</code>. Next week somebody joins the two into one query. The service still does the right thing, and the test is red. Such tests punish you for tidying up. Test what a visitor could notice: the status, the answer, and what the database says afterwards. Then you can rebuild the inside as often as you like, and the tests tell you whether anything changed for the people outside.</p>
<p>Some believe that a program is finished with testing when all lines have been run by some test. A tool can measure this, and the number is called coverage. It shows what is not tested at all, and that is useful. It says nothing about whether anybody looked at the results. A test without a single comparison gives full coverage and finds nothing but crashes.</p>
[[see]]
<p>So before you write a test, say in one sentence which mistake it shall catch. If you cannot find such a mistake, you do not need the test.</p>
''', viz=viz('axvlevel'), see=see('rust', 'rs-testing', 'Tests in Rust, the first steps', 'The attribute test, assert_eq and cargo test from zero.'),
 story=story('Five of six alarms were false', '27 May 2016, Google', '<p>John Micco reported on the tests at Google. About 1.5 percent of all test runs gave a flaky result, and almost 16 percent of the tests were flaky to some degree. When a test went from green to red, a flaky test was involved in about 84 percent of the cases. The company had tools to repeat such tests and to take the worst ones out of the way, and it still counted flaky tests as a serious loss of working time.</p>', 'https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html')),
 kw=['test', 'cargo test', 'test pyramid', 'unit test', 'integration test', 'end to end', 'flaky', 'coverage', 'behaviour'])

K.lesson('oneshot', 'Send a request without a network', fill('''
<p>A cook who wants to know whether the soup is good takes a spoon and tastes it in the kitchen. She does not open the restaurant, seat a guest, wait for the order and then look at his face. The soup is the same in both cases. The second way only adds more things that can go wrong and have nothing to do with the soup.</p>
<p>Many tests of web services open the restaurant. They start the server on a port, wait until it is ready, send a request over the network, and stop the server at the end. That works, until two tests want the same port, or the waiting time is too short on a busy machine. In Axum there is a spoon. It does not taste everything, though. Whether the door of the restaurant opens is a question it cannot answer.</p>
<h3>A router is only a function</h3>
<p>In the first chapter we moved the building of the routes into a function <code>app()</code> and promised that it would pay off. Here it does. A <code>Router</code> is a value. It takes a request and gives a response. The network code in <code>axum::serve</code> does nothing more than read bytes, build a request from them, and call the router. A test can build the request itself and call the router directly.</p>
[[viz]]
<p>The function that makes this call is <code>oneshot</code>. The name says that the service is used for one request and then given up. It comes from the crate <code>tower</code>, on which Axum is built, through the trait <code>ServiceExt</code>. Because it uses up the router, we clone the router first. The clone is cheap and shares the same state, so the second request sees what the first has changed.</p>
<h3>Two files instead of one</h3>
<p>Tests in the folder <code>tests</code> are programs of their own, and they can use only what a library offers. A project that consists of <code>main.rs</code> alone offers nothing. So we split it. <code>src/lib.rs</code> holds the service with <code>pub fn app</code>, and <code>src/main.rs</code> shrinks to the port and the settings. Look at how little is left there. What stands in <code>main.rs</code> is not tested, so it should be boring.</p>
[[oneshot]]
<p>The file <code>tests/common/mod.rs</code> contains the helper <code>send</code>. It builds the request, sends it, collects the body and gives back a small <code>Reply</code>. Building requests by hand takes six lines, and nobody writes tests that begin with six lines of ceremony. The time you put into such a helper comes back with the third test. It lies in a folder because Cargo would treat a file <code>tests/common.rs</code> as a test program of its own.</p>
<h3>Read one test slowly</h3>
<p>Take <code>a_loan_takes_one_copy</code>. It makes a shelf with 3 copies and builds the service around it. It sends a loan for 14 days. Then come three comparisons. The status must be 201. The body must be exactly this JSON, with 2 left. And a second request, which asks for the book, must also say 2. The third one is the most valuable. An answer can claim anything. The question afterwards shows whether something really happened.</p>
<p>The name of the test is a sentence. When it is red in half a year, you will read only this name at first. <code>a_loan_takes_one_copy</code> tells you what no longer holds. <code>test_lend_2</code> tells you nothing.</p>
<p>Each test makes its own shelf. The function <code>shelf(copies)</code> says in one word what is special about this test, the number of copies. The three tests run at the same time on different threads and cannot disturb each other, because they share nothing.</p>
<p>Test the layers in the same way. If the service must refuse a body that is too large, or put a request number into each answer, send such a request and look at the headers of the <code>Reply</code>. The layers are part of <code>app()</code>, so they are there without any extra work. This is also the place to check that an error of your own has the agreed JSON shape. Clients rely on that shape, and nobody notices when it changes by accident.</p>
<h3>What tokio::test does</h3>
<p>A test function in Rust is normally not async. The attribute <code>#[tokio::test]</code> puts a small runtime around it, so that <code>await</code> works. By default this runtime has a single thread. Two tasks inside it take turns at each <code>await</code> but never run at the same instant. For most tests that is good, because the result is always the same. A race between two handlers may stay hidden, however. If you want to provoke one, write <code>#[tokio::test(flavor = "multi_thread")]</code>, or test against the real database, as we will do.</p>
<h3>What this way does not see</h3>
<p>The request never passes through real bytes. A header that a browser writes in an odd way, a limit on connections, the clean stop at the end, and everything that lives in <code>main.rs</code> stay untested. A few settings of the server belong to this group too. For these you need two or three tests that open a port. If you do that, bind to port 0. The operating system then picks a free one, and <code>listener.local_addr()</code> tells you which. Two such tests never collide.</p>
<p>There is a trap with values that Axum puts into the request only when a real connection exists. The extractor <code>ConnectInfo</code> gives the address of the client, and with <code>oneshot</code> it fails with status 500. The layer <code>MockConnectInfo</code> supplies an address for tests.</p>
<p>Some teams avoid this style and call the handler function itself: <code>lend(State(shelf), Path(1), Json(loan)).await</code>. It is possible, since a handler is a normal async function. But then the path pattern, the extractors, the layers and the conversion of errors are all left out, and in a web service many mistakes sit exactly there. A handler that is never registered would pass such a test.</p>
<p><p>One more habit pays off early. Do not print the response and look at it. A test that prints and compares nothing is green forever. If you want to see what comes back while you write the test, add <code>dbg!(&amp;r.json)</code> and run <code>cargo test -- --nocapture</code>. Then turn what you have seen, once you agree with it, into an <code>assert_eq!</code>, and delete the print.</p>
<p>With <code>app()</code> and a helper of thirty lines you can now taste any part of the service in the kitchen, in about a millisecond.</p>
''', viz=viz('axvshot'),
 oneshot=prog('oneshot', {'src/lib.rs': TINY_LIB, 'src/main.rs': TINY_MAIN, 'tests/common/mod.rs': COMMON, 'tests/api.rs': TINY_TEST}, ['cargo test -q --test api'], notes={
   'src/lib.rs': {'pub fn app(shelf: Shelf)': 'The test brings the shelf, so it decides what is on it.', 'checked_sub(1)': 'None below zero, and this becomes 409.'},
   'src/main.rs': {'use library::': 'The name of the package is library, so this is our own lib.rs.'},
   'tests/common/mod.rs': {'app.clone().oneshot': 'Straight into the router. The clone shares the state.', 'res.into_body().collect()': 'Collects the pieces of the body. collect comes from http-body-util.'},
   'tests/api.rs': {'fn shelf(copies: u32)': 'The only thing in which the tests differ.', '["copies"], 2)': 'Asks the service what is true now.'}}, title='Three tests without a port')),
 kw=['oneshot', 'ServiceExt', 'lib.rs', 'main.rs', 'tests folder', 'tokio::test', 'multi_thread', 'port 0', 'ConnectInfo', 'MockConnectInfo', 'http-body-util'])

K.lesson('cases', 'Look for mistakes at the edges', fill('''
<p>A farmer walks around his meadow to see whether the fence is in order. He does not cross the middle, because there is nothing that could be broken. The cows get out at the fence, and mostly at the corners.</p>
<p>Rules in a program have fences too. "A loan lasts from 1 to 28 days" has one between 0 and 1 and one between 28 and 29. In the middle, at 14, hardly any version of the code is wrong. At the border it is quickly wrong, because somebody has written <code>&lt;</code> where <code>&lt;=</code> was meant. The fence of the farmer can be seen, and that is the difference. In a program you have to find out first where the fences are, and some of them nobody has thought of.</p>
[[viz]]
<p>Start with the three days from the middle and the wrong comparison. All three are green, and the mistake stays. With 0, 1, 28 and 29 it is found. These are the last good and the first bad value on each side. The number of tests is almost the same. Only the choice is better.</p>
<h3>Many cases, one test</h3>
<p>Nine cases as nine test functions would be nine times the same ten lines. Instead we write a <b>table test</b>: a list of cases, each with a name, the input and the expected result, and one loop that goes through them. A new case costs one line, and for this reason people really add them.</p>
[[red]]
<p>The test is red, and it is right. The first seven cases are fine. But somebody without a name can borrow a book, and somebody whose name consists of two spaces can too. Whoever wrote the service thought about the days and not about the name. The table makes you ask the question, because next to "zero days" an "empty name" suggests itself. This is the quiet use of tables. They show you the holes in your own thinking.</p>
<p>Look at how the message came about. The loop does not stop at the first mistake. It collects all of them in <code>wrong</code> and compares at the end. If it stopped at once, you would repair one, run again, and find the next. And each line has the name of the case. A bare "left: 201, right: 422" would not tell you which of the nine it was.</p>
<h3>Repair it and see it turn green</h3>
<p>The repair is one more condition in the handler. Here is the changed file, and the same test again.</p>
[[green]]
<p>Seeing red first is more than a ritual. A test that has never been red might be unable to turn red. Perhaps it sends the request to a wrong address, or it compares a value with itself. If you find a mistake in the wild, write the test before the repair, watch it fail, and then repair. From then on this mistake cannot come back without somebody noticing.</p>
<h3>Where to look for fences</h3>
<p>For numbers there are zero, one, minus one, the last allowed one and the next. For lists there are none, one, and a full page. For texts there are the empty one, one with only spaces, one with an apostrophe, one with letters of another alphabet, and a very long one. For times there are midnight, the end of February, and the night in which the clocks change. For anything with an owner there is the other person. And for each thing that can be done, there is doing it twice.</p>
<p>The table also contains cases that serde answers and not our code. Days as text, a missing field, a negative number: all of these are refused before the handler starts. Does it make sense to test what a library does? Here it does. We do not test serde. We test that our struct has the right types. If somebody makes <code>days</code> optional one day, this line turns red and asks whether that was intended.</p>
<p>The wanted results must come from the rule and not from the program. It is tempting to run the service once, copy its answers into the table, and call it a test. Then the table says that the program does what it does. The two holes with the name would have been written down as correct. Fill in the third column before you run anything, with the rule on the table in front of you. Where you do not know what is right, ask somebody, because then the users do not know it either.</p>
<h3>When a table is the wrong form</h3>
<p>All cases in a table should do the same thing with other values. If the loop needs an <code>if</code> for the third case and a flag for the fifth, the table has become a small program with its own mistakes. Then write separate tests. Nobody has to admire a test. It should be so simple that you can see that it is right, because there is no test for the test.</p>
<p>In a table, watch out for cases that influence each other. All nine use the same shelf. We put 100 copies on it, so that the loans of the early cases do not take the copy of a later one. With one single copy the second case would get 409, and you would search in the wrong place.</p>
<h3>Let the computer invent the cases</h3>
<p>There is a next step. You can describe a rule that must hold for every input, and let a crate such as <code>proptest</code> invent thousands of inputs. For the paging of the first chapter the rule would be that the limit is always between 1 and 50, whatever the numbers are. If it finds an input that breaks the rule, it makes it smaller and smaller until only the core is left, for instance <code>page = 0</code>. This is strong for calculations and for anything that is written and read back. For a handler with five clear cases the table is enough.</p>
<p>A hundred cases from the middle are worth less than four from the edge. Before you add a case, ask on which side of which fence it stands.</p>
''', viz=viz('axvcases'),
 red=prog('casesred', {'src/lib.rs': TINY_LIB, 'tests/cases.rs': CASES_TEST, 'tests/common/mod.rs': COMMON}, ['cargo test -q --test cases'], want_error=True, only=['tests/cases.rs'], sub=[(r"' \(\d+\) panicked", "' panicked")], notes={'tests/cases.rs': {'let cases: [': 'A name, the body, and the status we want.', 'wrong.push(format!': 'Collects, so that one run shows all mistakes.', 'assert!(wrong.is_empty()': 'The message lists the cases that failed.'}}, title='Nine cases, and two surprises'),
 green=prog('casesgreen', {'src/lib.rs': CASES_FIXED, 'tests/cases.rs': CASES_TEST, 'tests/common/mod.rs': COMMON}, ['cargo test -q --test cases'], only=['src/lib.rs'], notes={'src/lib.rs': {'l.member.trim().is_empty()': 'The new condition. Spaces are not a name.'}}, title='The repaired service')),
 kw=['table test', 'boundary', 'edge case', 'assert', 'regression test', 'red green', 'proptest', 'property'])

K.lesson('fake', 'Stand-ins for what you cannot call', fill('''
<p>In a film the hero jumps from a roof. The actor does not jump. A stand-in does it, dressed in the same coat, and in the next cut the actor gets up from the ground. The stand-in need not look like him or be able to speak his lines. For this one scene he only has to be able to do one thing, and he does it whenever the director says so.</p>
<p>Our library sends a mail when a book is late. A test must not send real mails. It would also be slow, it would need a password, and it would fail when the provider has a bad day. And there is a scene that no real provider will play for you at the push of a button: the one in which he does not answer. So the test gets a stand-in, usually called a <b>fake</b>. The comparison ends where the film is cut. A stand-in is recognised only by the audience. A fake that behaves differently from the real thing can fool you, and we come back to that.</p>
<h3>Say what you need</h3>
<p>The service should not know who sends the mail. It should only know that there is something that can send. In Rust you write this down as a <b>trait</b>: a list of functions that a type must have. Our trait is called <code>Mailer</code>, and it has one function.</p>
[[fake]]
<p>Look at <code>app</code> first. It is written for any type <code>M</code> that is a <code>Mailer</code>. The program in production passes the real sender, and the test passes <code>FakeMail</code>. The handler <code>remind</code> is the same in both cases. The compiler makes a version for each type, so this costs nothing while the program runs.</p>
<p>The signature with <code>impl Future + Send</code> looks heavier than a plain <code>async fn</code>. Inside a trait, an <code>async fn</code> does not promise that its future can move between threads, and Axum needs this promise. In the implementation you may write <code>async fn</code> again, as <code>FakeMail</code> does. If you want to choose the sender while the program runs, for example from a setting, the crate <code>async-trait</code> makes traits that work behind an <code>Arc&lt;dyn Mailer&gt;</code>.</p>
<h3>Four scenes</h3>
<p>The fake writes down what it was asked to send, and it has two switches, broken and slow. With this each test is short.</p>
<p>In the first, Asha is three days late. The test asks for more than a 200. It looks into the notebook of the fake: one mail, to asha, and the text contains the title and the three days. It does not compare the whole text. If somebody writes "Kindly bring it back" tomorrow, this test stays green, because nothing important has changed.</p>
<p>The second test makes sure that something does not happen. A book in time gets no mail. Such tests are easily forgotten, and they are the ones that save you from sending ten thousand reminders by accident.</p>
<p>The third switches the provider off. The service must answer 502, which means that a service behind us has failed. In the fourth the provider does not answer for sixty seconds. The handler has a time limit of 3 seconds, and the test checks that exactly 3 seconds passed. Yet all four tests together took almost no time. How this is possible is the subject of the lesson after next.</p>
<h3>Fake, mock, stub</h3>
<p>You will hear these three words, and people use them as they like. A <b>stub</b> gives fixed answers. A <b>fake</b> is a small working version, like ours with its notebook. A <b>mock</b> is told in advance which calls it has to expect, and it fails when they come differently. Crates such as <code>mockall</code> write mocks for you. They are practical and tempt you to test each call inside your program. Then the tests break with every rebuilding, as you read in the first lesson. A fake of fifteen lines is often the better investment, since all tests can use it.</p>
<p>One detail of our fake is easy to overlook. It is cloned, and still the test sees what the service has sent. The notebook sits behind an <code>Arc</code>, so all clones write into the same one. If you forget the <code>Arc</code>, the service writes into its own copy, the notebook of the test stays empty, and the test for "no mail was sent" is green for the wrong reason.</p>
<h3>What not to replace</h3>
<p>The most common mistake is to put a stand-in in front of everything, the database included. Then the tests check whether your code calls the function that you have written to be called. They stay green when the SQL contains a typing mistake, when the owner is missing in the condition, and when two people get the last copy. For a program whose work is done in SQL, the database is not a neighbour. It is a part of the program.</p>
<p>The line runs along ownership. Replace what belongs to somebody else and what you cannot control: the mail provider, the payment service, the weather. Do not replace what is yours. A real PostgreSQL on your own machine is fast and does what you tell it.</p>
<h3>When the fake lies</h3>
<p>The provider changes his interface, and the fake does not. All tests are green, and in the evening no mail goes out. Against this there are two remedies. Keep the real sender thin, so that it contains no decisions, only the call. And write one or two tests against the real provider, or against the test system that most providers offer. Mark them with <code>#[ignore]</code> and run them once a night with <code>cargo test -- --ignored</code>, not with each change.</p>
<p>In between there is a third way for services that speak HTTP. The crate <code>wiremock</code> starts a small server on your machine that gives prepared answers. Then your real sender is tested as well, with its headers and its handling of errors, and only the other side is played.</p>
<p>Before you write a trait only for testing, ask whether you need it. A trait with one real implementation and one fake is fine at a border such as the mail. A trait for each struct of your program doubles the number of places in which to look for something.</p>
<p>At the borders use stand-ins that can fail on command. Inside your own four walls use the real thing.</p>
''', fake=prog('fake', {'src/lib.rs': MAIL_LIB, 'tests/reminders.rs': MAIL_TEST, 'tests/common/mod.rs': COMMON}, ['cargo test --test reminders 2>/dev/null'], only=['src/lib.rs', 'tests/reminders.rs'], notes={
   'src/lib.rs': {'pub trait Mailer': 'All that the service knows about mails.', '-> impl Future<Output': 'Send is needed, because handlers move between threads.', 'match timeout(': 'Never wait for a foreign service without a limit.', 'pub fn app<M: Mailer>': 'Works with each type that can send.'},
   'tests/reminders.rs': {'struct FakeMail': 'A notebook and two switches.', 'mail.clone())': 'The test keeps one handle, the service gets the other. Both see the same notebook.', '.is_empty());': 'Nothing happened, and that is what we wanted.', 'start_paused = true': 'Explained in the lesson about time.'}}, title='A mail service that obeys the test')),
 kw=['fake', 'mock', 'stub', 'trait', 'generic', 'Mailer', 'async fn in trait', 'async-trait', 'mockall', 'wiremock', '502', 'timeout', 'ignore'])

K.lesson('db', 'A fresh database for every test', fill('''
<p>In a hotel each guest finds a clean room. The bed is made, the glasses are in their place, and nothing tells of the person who left in the morning. Imagine a hotel in which all guests share one room. Each finds what the last one left behind, and in the evening they quarrel about whose toothbrush it is.</p>
<p>Tests with one common database are such guests. The first adds <i>Dune</i>, the second also wants to add <i>Dune</i> and gets a 409. Run alone, each of them is green. In a hotel a new room for each guest costs money. A new database in PostgreSQL costs some milliseconds, and so we can afford what no hotel can.</p>
[[viz]]
<p>The animation shows both. With a shared database test B counts the books of test A too. It does not help to run them one after the other, since the books stay. Some people clean up at the end of each test. But a test that fails ends early and never cleans, so one red test makes the next three red as well.</p>
<h3>One attribute does it all</h3>
<p>sqlx has the attribute <code>#[sqlx::test]</code>. A test function with it takes a <code>PgPool</code> as its argument. Before the test starts, sqlx creates a database with a name of its own, runs all files of <code>migrations</code> in it, and hands you the pool. If the test is green, the database is deleted afterwards. If it is red, it stays, so that you can look inside.</p>
<p>The attribute only needs <code>DATABASE_URL</code>, with a user that may create databases. As a side effect your migrations are run from the first to the last in each test. A broken one is noticed at once.</p>
<p>Most tests need some rows to begin with. They come from a <b>fixture</b>, a file with SQL in <code>tests/fixtures</code>, which is named in the attribute. Ours creates two books and three members. The hash in it was made once with the program from the last chapter. Were we to calculate it for each member in each test, every test would take 45 milliseconds longer.</p>
[[db]]
<p>These four tests use the complete service of the last chapter, with its login, sessions, roles and loans. The function <code>login</code> goes through the front door. It sends name and password and takes the cookie from the answer. It would be quicker to write a session directly into the table. But then no test would notice when the login is broken.</p>
<h3>Four tests and what each can see</h3>
<p>The first lends a book and then asks the database, not the service. The copies are 0 and one loan belongs to asha. If the handler had forgotten the <code>commit</code>, the answer would have been 201 all the same, and only this look into the tables would have told us.</p>
<p>The second goes through four people with one loan. Nobody gets 401, the owner 200, another member 404, the librarian 200. It is a table test again, and it guards the most important line of the whole service, the owner in the condition. The third sends an old cookie after the logout. You remember that a logout which only clears the cookie in the browser looks perfect from the outside.</p>
<p>The fourth starts 20 loans together for a book with 5 copies. Exactly 5 must succeed, 15 must be refused, and the table must contain 5 loans. The pool gives each task its own connection, so the statements really overlap in the database. This is the experiment from the chapter on data, turned into a guard that never sleeps.</p>
<p>All four together took less than half a second, on databases that did not exist before and are gone now.</p>
<p>Keep fixtures small. It is tempting to have one large file with fifty books and twenty members that serves every test. After a year nobody dares to change a row, since some test somewhere counts on it. Two books and three members are enough for nearly everything here. If a test needs something special, it adds it itself in its first lines, and the reader sees at once what matters.</p>
<h3>Why not a transaction that is rolled back</h3>
<p>Another method is popular. Each test opens a transaction, works in it, and rolls it back at the end. It is even faster, and nothing is left behind. But our service opens transactions of its own and takes connections from a pool. It would have to be rebuilt so that everything runs over the one connection of the test. The fourth test would then be impossible, because on one connection there is no race. A database per test lets the service be as it is.</p>
<h3>Why not SQLite, or an imitation</h3>
<p>Others test with a small database in memory and use PostgreSQL only in production. This saves the installation and costs the truth. The types differ, <code>FOR UPDATE</code> does not exist there, errors have other codes, and the checked macros want the database for which they were compiled. A green test then says that the program would work with a database that you do not use.</p>
<p>If you do not want to install PostgreSQL, a container is enough: <code>docker run -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:16</code>. The crate <code>testcontainers</code> can start it from the test. For a daily routine a server that simply runs is quicker.</p>
<h3>When it becomes slow</h3>
<p>With 300 such tests you will feel the time. Each needs a new database and all migrations. First check whether every test needs the database at all, since a rule about days can be checked one size smaller. Then look for slow parts such as the password hash. And <code>cargo test -- --test-threads=4</code> limits how many run together, in case the server runs out of connections. If the error "too many clients" appears, that is the reason: each test has its own pool.</p>
<p>Clean rooms are worth this little effort. A test that passes alone, passes with the others, and passes in any order is a test you can believe.</p>
''', viz=viz('axviso'),
 db=prog('db', DBF(), ['cargo test --test library 2>/dev/null'], pg=True, only=['tests/fixtures/library.sql', 'tests/library.rs'], notes={
   'tests/fixtures/library.sql': {"('Dune', 1), ('Emma', 5)": 'One book for the last copy, one for the crowd.', "'librarian'": 'Meera works here.'},
   'tests/library.rs': {'async fn login(': 'Through the front door, as a browser would.', '#[sqlx::test(fixtures("library"))]': 'A new database, all migrations, then this file.', 'async fn a_loan_changes_both_tables(db: PgPool)': 'The pool of the new database.', '("ravi", &*ravi, 404)': 'The most important case of the whole file.', 'tokio::spawn(': 'All twenty are on their way before the first is answered.'}}, title='The whole library, with a database for each test')),
 kw=['sqlx::test', 'fixture', 'isolation', 'PgPool', 'migrations in tests', 'rollback', 'SQLite', 'testcontainers', 'race test', 'test-threads', 'too many clients'])

K.lesson('time', 'Turn the clock yourself', fill('''
<p>In the theatre an hour passes between the second and the third act. The light goes out, somebody turns the hands of the clock on the wall, and the light goes on. Nobody in the audience has waited for an hour, and everybody believes it.</p>
<p>Programs wait too. A login is locked for a minute. A failed call is repeated after one, two and four seconds. A session ends after 14 days. If a test wants to see this with a real clock, somebody has to wait. People then write tests with a pause of 61 seconds, and after the tenth of these nobody runs the tests any more. Or they make the pause short, 50 milliseconds, and on a busy machine it is sometimes not enough. So the test is slow or flaky, and often both.</p>
<h3>Whose clock is it</h3>
<p>Tokio has its own clock. All functions in <code>tokio::time</code> use it: <code>sleep</code>, <code>timeout</code>, <code>interval</code> and <code>Instant::now</code>. Normally it follows the clock of the computer. In a test it can be stopped with <code>#[tokio::test(start_paused = true)]</code>. For this Tokio needs the feature <code>test-util</code>.</p>
<p>A stopped clock alone would be of no use, since a <code>sleep</code> would never end. So Tokio follows a rule. When all tasks are waiting and nobody has any work, it sets the clock to the moment of the next alarm. The sleeping task wakes up and believes that its time has passed.</p>
[[viz]]
<p>Play the setting with three failures. Inside the program 7 seconds go by, and on your wall none. Then switch to the real clock. The sequence is the same, only now you sit there and wait. This picture is why the test of the mail service in the lesson on stand-ins could check a limit of 3 seconds, although its partner slept for sixty.</p>
<h3>The lock of the login, and a patient call</h3>
<p>The program has two parts. The first is the limiter of the last chapter. One word was changed: it takes <code>Instant</code> from Tokio and no longer from the standard library. The standard clock cannot be stopped. The second part is a function <code>retry</code>, which calls something until it works and waits longer each time.</p>
[[time]]
<p>Look at the first test. Five attempts are allowed. The sixth, with a capital letter in the name, gets the message to wait for 60 seconds. Another name is not affected. Then <code>advance</code> turns the clock by 59 seconds, and the answer is 1 second. One more second, and the login is open again. With these two steps the border is tested exactly, on both sides, as the lesson on edges demanded. With a real clock you could never test the 59th second, because you would not hit it.</p>
<p>The second test writes down at which second each call came: 0, 1, 3 and 7. The pauses were 1, 2 and 4. If somebody writes <code>pause += pause</code>, nothing changes. If somebody forgets the doubling, the list is 0, 1, 2, 3, and the test is red. The third test makes sure that nobody is called again after a success.</p>
<h3>Where the stopped clock does not reach</h3>
<p>It turns only the clock of Tokio. Three others go on as before. <code>std::time::Instant</code> and <code>SystemTime</code> ask the operating system. <code>std::thread::sleep</code> really sleeps, also in a test. And <code>now()</code> in SQL is the clock of the database.</p>
<p>The last one matters to us, because our sessions end by <code>expires_at &gt; now()</code>. You cannot turn the clock of PostgreSQL. But you can change the row. A test logs in, moves <code>expires_at</code> one minute into the past with an <code>UPDATE</code>, and then sends the cookie. It does not matter whether the clock goes forward or the date goes back.</p>
<p>Also be careful when a paused test talks to something real, a database for example. While the test waits for the answer from the network, no task has work. Tokio may think that everybody is asleep and jump to the next alarm. That alarm can be the time limit of the pool, and then the test fails with <code>PoolTimedOut</code> after no time at all. So use the paused clock for logic without a network, and the real clock with the database.</p>
<h3>For dates, pass the time in</h3>
<p>For rules with dates there is a simpler way than any trick. Write the function so that it gets the time as an argument. Not <code>fn is_overdue(loan: &amp;Loan) -&gt; bool</code>, which asks the clock secretly, but <code>fn is_overdue(loan: &amp;Loan, today: Date) -&gt; bool</code>. Then a test can say what day it is, the 29th of February included. The handler asks for the date once and passes it on. The same helps with random numbers. What a function receives, a test can choose.</p>
<p>Repeating jobs can be tested in the same manner. If something shall run every hour, a paused test advances the clock by three hours and expects three runs. And if the job itself takes longer than an hour, you can find out here what happens then, before it happens on the server.</p>
<h3>Sleeping in tests</h3>
<p>If you find a line such as <code>sleep(Duration::from_millis(100))</code> in a test, it nearly always stands for "it should be ready by then". On your machine it is. On the build machine, with eight other jobs, it is not, once in fifty runs. Wait for the event and not for a time. Let the task send a message through a channel when it is done, or ask again every few milliseconds, with an upper limit of some seconds. In the good case this is even faster.</p>
<p>Many people treat a flaky test with a repetition: if it fails, run it again. That hides the symptom, and sometimes the flaky test is the only one that has noticed a real race in your program. Find out why it is different on the second run. Then you know whether the test or the service needs the repair.</p>
<p>Let time be something that the test decides. Then no test has to wait for it.</p>
''', viz=viz('axvclock'),
 time=prog('time', {'src/lib.rs': TIME_LIB, 'tests/time.rs': TIME_TEST}, ['cargo test --test time 2>/dev/null'], notes={
   'src/lib.rs': {'use tokio::time::Instant;': 'The one change that makes the limiter testable.', 'impl AsyncFnMut()': 'An async closure that may be called several times.', 'pause *= 2;': '1, 2, 4 seconds.'},
   'tests/time.rs': {'Err(60)': 'Asha with a capital letter is the same person.', 'advance(Duration::from_secs(59))': 'Turns the clock by hand.', 'assert_eq!(calls, [0, 1, 3, 7]);': 'The seconds at which the calls came.'}}, title='A minute and seven seconds, in no time')),
 kw=['tokio::time', 'start_paused', 'advance', 'test-util', 'Instant', 'sleep', 'retry', 'backoff', 'flaky', 'clock', 'expires_at'])

K.lesson('ci', 'Break it on purpose, then let a machine watch', fill('''
<p>In a school there is a fire drill twice a year. Nobody waits for a fire to find out whether the bell works. Somebody presses the button on a quiet morning, and then it turns out that the bell on the second floor has been silent since the painters were there.</p>
<p>A test is a bell. As long as it is green, you do not know whether it is watching or broken. The only way to find out is to light a small fire. You break the program on purpose, in the place that the test should guard, and look whether it rings. Unlike in a school, nobody has to stand in the rain for it, and it takes a minute.</p>
<h3>First fire: forget the owner</h3>
<p>In the query for one loan we remove the condition that the loan must belong to the person. That is what a colleague might do who tidies up the code on a Friday. Everything still compiles. The checked macro is content too, because the SQL is correct. It only answers another question.</p>
[[owner]]
<p>The bell rings. The message says <code>ravi</code>, and that he got 200 where 404 was right. Whoever reads this knows at once that a member can see the loan of another. The word came into the message because the comparison has a third argument, the name of the person. Without it you would read only the two numbers.</p>
<h3>Second fire: read, then write</h3>
<p>The next change looks harmless and even more readable. Instead of the one statement with <code>copies &gt; 0</code>, the handler reads the number, compares it in Rust, and writes the new one. The other three tests stay green. The one with twenty people does not.</p>
[[race]]
<p>In place of 5 loans there were many more. The exact number changes from run to run, and it is always far too high here. Because such a test depends on timing, it does not have to catch the race every time. With twenty tasks and a database it does so reliably enough. If a race test is red only once in ten runs, increase the number of tasks, and never write it off as flaky.</p>
<p>This method has a name, <b>mutation testing</b>, and there is a tool for it. <code>cargo mutants</code> makes many small changes in your code, one after the other, and runs the tests each time. At the end it lists the changes that nobody noticed. Each line in this list is a place where you could break the program without any alarm. It takes long, so let it run at night.</p>
<h3>Let a machine do it for every change</h3>
<p>Tests that somebody has to start are forgotten on the day before the holidays. So a server runs them for each change, before it goes into the common code. This is called <b>continuous integration</b>, short CI. With GitHub it needs one file in the repository.</p>
[[yml]]
<p>Go through it from the top. For each push and each pull request a fresh machine starts. Beside it runs PostgreSQL 16 in a container, and the lines with <code>health</code> make the job wait until the database answers. Then the code is fetched and Rust is installed in the version we name. The next step brings back the compiled crates of the last run. Without it each run would compile everything anew, which takes some minutes.</p>
<p>Then come three questions, the cheapest first. <code>cargo fmt --check</code> asks whether the code is formatted. <code>clippy</code> looks for common mistakes, and <code>-D warnings</code> turns each hint into an error. At last <code>cargo test</code> runs everything. With <code>SQLX_OFFLINE</code> the macros read the folder <code>.sqlx</code>, since the database is empty while compiling. If somebody has changed a query and forgotten <code>cargo sqlx prepare</code>, the build stops here and says so.</p>
<p>In the settings of the repository you can demand that this job is green before anybody can merge. Only with this rule does the CI protect something. Otherwise it is a lamp in a room that nobody enters.</p>
<h3>Keep it fast</h3>
<p>If the answer takes three minutes, people wait for it. If it takes thirty, they begin something else, and the red result comes when they have forgotten what they did. So measure the time and defend it. Most of it goes into compiling. The cache helps, few dependencies help, and <code>cargo nextest</code>, another program that runs tests, starts them more evenly. A slow test for the whole system can run after the merge or at night.</p>
<p>When the CI is red and your machine is green, do not push small guesses until it works. Look for the difference. It is usually one of four: another version of the compiler, a file that you forgot to commit, a variable of the environment, or the number of processor cores, which changes the timing. You can run the same commands as in the file on your machine, one after the other, with a fresh copy of the repository. In most cases the reason shows itself there.</p>
<h3>Costs and limits</h3>
<p>A test suite is code, and it has to be cared for. For a program that you throw away next week, a few requests by hand are enough. For a service that lives for years, tests are what lets you change it without fear in the third year. A rough order of work: first the paths on which money or private data depends, then the mistakes that have happened once, then the edges, and only at the end the rest.</p>
<p>Tests show that a mistake is there. They cannot show that none is. A green run says that everything you have thought of still works. The rest will show itself in production, and there you need other eyes: logs, numbers and alarms. They are the subject of the next chapter.</p>
<p>When you write the next test, light the fire once before you go home. A bell that you have heard is worth more than ten that you have only seen.</p>
''', owner=prog('redowner', DBF(NO_OWNER), ['cargo test -q --test library somebody_else 2>&1'], pg=True, want_error=True, only=[], sub=[(r"' \(\d+\) panicked", "' panicked")], title='The condition on the owner is gone'),
 race=prog('redrace', DBF(TWO_STEPS), ['cargo test -q --test library twenty 2>&1'], pg=True, want_error=True, only=[], sub=[(r"' \(\d+\) panicked", "' panicked")], title='Read, decide in Rust, write back'),
 yml=show('.github/workflows/test.yml', CI.strip(), at(CI.strip(), {'on: [push': 'For each push and each pull request.', 'image: postgres:16': 'The same major version as in production.', '--health-cmd': 'The steps start only when the database is ready.', 'DATABASE_URL:': 'sqlx::test creates its databases on this server.', 'SQLX_OFFLINE:': 'The macros use the folder .sqlx.', 'rustup toolchain install': 'A fixed version. A new compiler can bring new warnings, and you want to choose the day.', 'rust-cache@v2': 'Brings back the compiled crates.', 'cargo clippy': 'Hints count as errors.'}), 'yaml')),
 kw=['mutation testing', 'cargo mutants', 'continuous integration', 'CI', 'GitHub Actions', 'clippy', 'cargo fmt', 'service container', 'SQLX_OFFLINE', 'nextest', 'rust-cache'])

K.lesson('levels', 'Practice: a net under your library', fill('''
<p>The ladder shows how far you can go, and the lab puts a net under the library of the last chapter. The Assignments tab has three tasks that run in the browser.</p>
[[ladder]]
[[grow]]
[[lab]]
<h3>Two larger assignments</h3>
<p><b>Medium.</b> Test the registration with a table. Which names and passwords must be refused, and what about a name that exists in capital letters? Write the table first and guess the results. You will find at least one case in which the service of the last chapter does something you do not want. Repair it.</p>
<p><b>Hard.</b> Test that a session ends. Log in, move <code>expires_at</code> into the past, and expect 401. Then write a function <code>clean_sessions</code> that deletes old rows, and a test which shows that it deletes the old ones and keeps the others. Break both functions on purpose, once each, and look whether the bells ring.</p>
''', ladder=ladder('<p>A test sends a request into <code>app()</code> and compares status and body with what should be there.</p>',
        '<p>A helper for requests, table tests for the edges, a fake for the mail, and names that are sentences.</p>',
        '<p>A new database for each test with <code>sqlx::test</code>, a race with twenty tasks, a stopped clock, and a CI that must be green.</p>',
        '<p>Properties instead of examples, mutation testing, tests against the test systems of providers, and an eye on the time the whole suite takes.</p>'),
 grow=grow('One request and one assert.', 'Tables, fakes, fixtures.', 'Races, clocks, mutations and CI.'),
 lab=lab('tests for the library', '<ol><li>Download the project with the database tests, set <code>DATABASE_URL</code>, and run <code>cargo test</code>.</li><li>Add a test: a member who is not a librarian gets 403 for <code>POST /books</code>.</li><li>Add a test: the second member who wants the only copy of <i>Dune</i> gets 409, and the table has one loan.</li><li>Make a test red on purpose and look for its database with <code>psql -l</code>. Its name begins with <code>_sqlx_test</code>.</li><li>Remove the line with <code>tx.commit()</code> from <code>loans.rs</code>. Which test notices it?</li><li>Run <code>cargo test</code> ten times in a row. If one run differs from the others, find out why.</li><li>Put the workflow file into your repository and open a pull request with a broken test.</li></ol>')),
 kw=['beginner', 'expert', 'lab', 'assignments', 'psql', 'commit test'])

K.lesson('recap', 'Chapter summary', fill('''
<p>The library is guarded now. A command of a few seconds checks requests, edges, stand-ins, the database, races and the clock, and a machine runs it for each change. You have also seen the bells ring. What is still missing is the world outside: a server on which the program runs day and night while you sleep.</p>
[[recap]]
[[files]]
''', recap=recap([
    '<b>Choose</b> the smallest test that can see the mistake. For a web service that is mostly a request into the router.',
    '<b>oneshot</b> sends it without a port. <code>app()</code> lives in <code>lib.rs</code>, and <code>main.rs</code> stays boring.',
    '<b>Edges</b>: the last good and the first bad value, in a table with names. Collect all failures.',
    '<b>Fakes</b> stand in for foreign services, and they can fail on command. The database is not foreign.',
    '<b>#[sqlx::test]</b> gives each test its own database with migrations and fixtures.',
    '<b>Time</b>: <code>start_paused</code> and <code>advance</code>. Never sleep in a test to wait for something.',
    '<b>Break it once</b> to hear the bell, and let the CI run everything.'],
    'Ready for production: settings, logs, metrics, jobs, a clean stop, and a small program to ship.'),
 files=files('Three tasks without crates: pick the edges of a range, follow a clock through a retry, and run a table of cases.')),
 kw=['summary', 'recap'])

K.quiz('e', 'What does oneshot do?', ['It gives one request to the router and returns the response, without a port', 'It starts the server for one minute', 'It runs a test only once', 'It sends a request over the network'], 0, 'A spoon in the kitchen.', 'The router is a value that turns a request into a response. The network is only needed when somebody outside wants to talk to it.')
K.quiz('e', 'A loan may last 1 to 28 days. Which days are the best to test?', ['0, 1, 28 and 29', '7, 14 and 21', '14 only', '100 and 200'], 0, 'Along the fence.', 'A wrong comparison shows itself only beside the border. The middle is green with and without the mistake, and 100 finds only a missing limit.')
K.quiz('e', 'What does #[sqlx::test] give to a test?', ['A new database with all migrations', 'A copy of the production data', 'A fake that imitates a database', 'A lock, so that tests run one after the other'], 0, 'A clean room for each guest.', 'It is a real PostgreSQL database with its own name. It is deleted when the test is green, and it stays when the test is red.')
K.quiz('e', 'Why does the project have a lib.rs beside main.rs?', ['Tests in the folder tests can only use a library', 'Axum demands it', 'It makes the program faster', 'main.rs may contain only one function'], 0, 'What can another program use?', 'Each file in tests is a program of its own. It can import app from the library, and it cannot import anything from main.rs.')
K.quiz('m', 'A test with a login works alone and fails together with the others. What do you suspect first?', ['The tests share data', 'The computer is too slow', 'A bug in cargo', 'A wrong status code'], 0, 'Two cooks, one pot.', 'The test itself did not change, only its company. Look for a shared database, a fixed port or a static variable.')
K.quiz('m', 'With start_paused, a program sleeps for 60 seconds. How long does the test take?', ['Almost no time, because Tokio turns the clock forward', '60 seconds', 'Forever, because the clock stands still', '1 second'], 0, 'When everybody sleeps.', 'If no task has work, Tokio sets the clock to the next alarm. That works only for tokio::time and not for std::thread::sleep.')
K.quiz('m', 'Which of these should be replaced by a fake?', ['The mail provider', 'The database of the service', 'The router', 'The function that calculates the fine'], 0, 'Whose is it?', 'Foreign services are slow, cost money and do not fail when you want them to. The other three are parts of your own program and should be tested as they are.')
K.quiz('m', 'Why does the table test collect the failures instead of stopping at the first?', ['One run then shows all cases that are wrong', 'It is faster', 'assert cannot be used in a loop', 'So that the test stays green'], 0, 'What do you want to read?', 'You see the pattern at once, for example that all cases with an empty name fail. An assert in the loop is allowed, but it hides everything behind the first failure.')
K.quiz('h', 'A test lends a book and checks only that the answer is 201. The handler forgets commit. What happens?', ['The test is green, although no loan was stored', 'The test is red', 'It does not compile', 'sqlx reports an error'], 0, 'An answer can claim anything.', 'The queries succeed, and the rollback comes silently when tx is dropped. Ask again after the request, through the service or in the table.')
K.quiz('h', 'All handlers use a fake store in the tests. Which mistake stays invisible?', ['A query without the condition on the owner', 'A wrong path in the router', 'A wrong status for a missing book', 'A handler that panics'], 0, 'What does the fake replace?', 'The SQL is not run at all. Router, status codes and panics are still tested. That is why the database should be real.')
K.quiz('h', 'A test of the paused clock talks to PostgreSQL and fails at once with PoolTimedOut. Why?', ['While waiting for the network Tokio thought that all tasks sleep, and jumped to the time limit', 'The database is down', 'The pool is too small', 'PostgreSQL also stopped its clock'], 0, 'Which alarm comes next?', 'The next alarm on the clock of Tokio was the limit of the pool. Use the paused clock for logic without a network.')
K.quiz('x', 'Interview: how do you know that your tests are worth something?', ['I break the code in the places they guard and see whether they turn red', 'The coverage is 100 percent', 'They have been green for a year', 'There are more tests than functions'], 0, 'The fire drill.', 'Coverage counts lines that ran, not results that were checked. Being green for a year fits a good test and also one that can never fail.')
spread(K)

K.calc('e', 'A rule allows 5 to 20 pages. How many values do you test if you take the last good and the first bad one on each side?', '4', 'Two on each side.', ['Lower side: 4 and 5.', 'Upper side: 20 and 21.', eq('2 + 2 = 4')], check=4)
K.calc('e', 'A retry waits 2, 4 and 8 seconds between four attempts. At which second does the fourth attempt come?', '14', 'Add the pauses.', ['After the first pause it is second 2.', 'After the second it is 2 + 4 = 6.', eq('6 + 8 = 14')], check=14)
K.calc('m', '300 tests need 40 ms each and run 8 at a time. How many ms does the suite take at least?', '1500', 'All the work first.', ['300 × 40 = 12000 ms of work.', '8 run side by side.', eq('12000 / 8 = 1500')], check=1500)
K.calc('m', 'A flaky test fails by chance in 2 of 100 runs. You have 50 such tests. How many false alarms do you expect in one run of the suite?', '1', 'Multiply.', ['One test gives 2 / 100 of an alarm per run.', '50 tests.', eq('50 × 2 / 100 = 1')], check=1)
K.calc('h', '30 people want a book with 7 copies at the same time. The test counts the answers 409. Which number is right?', '23', 'Who gets nothing?', ['7 people get a copy.', 'All others are refused.', eq('30 − 7 = 23')], check=23)
K.calc('h', 'A login allows 5 attempts in 60 seconds. The first attempt was at second 0, the fifth at second 40. A sixth comes at second 45. How many seconds must it wait, counted from the first attempt?', '15', 'The minute began with the first.', ['The window ends at second 60.', 'It is second 45 now.', eq('60 − 45 = 15')], check=15)

K.assign('edges', 'e', 'The edges of a range',
         '<p>Write <code>edges(low: i64, high: i64) -&gt; Vec&lt;(i64, bool)&gt;</code> for a rule that allows all numbers from low to high. Return the values to test in rising order, each with whether it is allowed: the one below low, low, high, and the one above high. If low equals high, this value appears once.</p>',
         '''
fn edges(low: i64, high: i64) -> Vec<(i64, bool)> {
    todo!()
}
''', [('edges(1, 28)', '[(0, false), (1, true), (28, true), (29, false)]'), ('edges(5, 5)', '[(4, false), (5, true), (6, false)]'), ('edges(-1, 0)', '[(-2, false), (-1, true), (0, true), (1, false)]')],
         '''
fn edges(low: i64, high: i64) -> Vec<(i64, bool)> {
    let mut v = vec![(low - 1, false), (low, true), (high, true), (high + 1, false)];
    v.dedup();
    v
}
''', 'Write all four into a vec. dedup removes equal neighbours.', '<p>With such a function a table test can build its own cases, for any rule with a lower and an upper limit.</p>')
K.assign('clock', 'm', 'A retry on paper',
         '<p>A call needs no time and fails <code>fails</code> times before it works. After each failure the program waits, first <code>first</code> seconds, then twice as long each time, but never longer than <code>cap</code>. It makes at most <code>max</code> calls. Write <code>calls(fails: usize, first: u64, cap: u64, max: usize) -&gt; Vec&lt;u64&gt;</code> that returns the second of each call.</p>',
         '''
fn calls(fails: usize, first: u64, cap: u64, max: usize) -> Vec<u64> {
    todo!()
}
''', [('calls(9, 1, 60, 4)', '[0, 1, 3, 7]'), ('calls(0, 1, 60, 4)', '[0]'), ('calls(2, 5, 60, 10)', '[0, 5, 15]'), ('calls(9, 10, 20, 5)', '[0, 10, 30, 50, 70]'), ('calls(3, 1, 60, 0)', '[]')],
         '''
fn calls(fails: usize, first: u64, cap: u64, max: usize) -> Vec<u64> {
    let (mut now, mut pause) = (0, first.min(cap));
    let mut out = Vec::new();
    for _ in 0..max.min(fails + 1) {
        out.push(now);
        now += pause;
        pause = (pause * 2).min(cap);
    }
    out
}
''', 'The number of calls is the smaller one of max and fails plus one.', '<p>The upper limit for the pause is important in practice. Without it the tenth pause would last more than eight minutes.</p>')
K.assign('table', 'h', 'Run a table of cases',
         '<p>Write <code>run(cases: &amp;[(&amp;str, i64, u16)], check: fn(i64) -&gt; u16) -&gt; Result&lt;usize, Vec&lt;String&gt;&gt;</code>. Each case has a name, an input and the wanted status. If all fit, return <code>Ok</code> with the number of cases. Otherwise return <code>Err</code> with one line for each wrong case, in the form <code>name: wanted 422, got 201</code>. A table without cases is a mistake: return <code>Err</code> with the line <code>no cases</code>.</p>',
         '''
fn run(cases: &[(&str, i64, u16)], check: fn(i64) -> u16) -> Result<usize, Vec<String>> {
    todo!()
}
''', [('run(&[("one", 1, 201), ("zero", 0, 422)], |d| if d >= 1 { 201 } else { 422 })', 'Ok(2)'), ('run(&[("one", 1, 201), ("too long", 29, 422)], |d| if d >= 1 { 201 } else { 422 })', 'Err(["too long: wanted 422, got 201"])'),
      ('run(&[], |_| 200)', 'Err(["no cases"])'), ('run(&[("a", 1, 1), ("b", 2, 2)], |_| 3).unwrap_err().len()', '2')],
         '''
fn run(cases: &[(&str, i64, u16)], check: fn(i64) -> u16) -> Result<usize, Vec<String>> {
    if cases.is_empty() {
        return Err(vec!["no cases".to_string()]);
    }
    let wrong: Vec<String> = cases
        .iter()
        .filter_map(|&(name, input, want)| {
            let got = check(input);
            (got != want).then(|| format!("{name}: wanted {want}, got {got}"))
        })
        .collect();
    if wrong.is_empty() { Ok(cases.len()) } else { Err(wrong) }
}
''', 'filter_map keeps the wrong ones, and then on a bool makes an Option.', '<p>The rule about the empty table is not a joke. A test that reads its cases from a folder and finds none is green and tests nothing.</p>')

K.must('Which test', 'The smallest one that can see the mistake: function, router, router with database, whole system.')
K.must('oneshot', 'app() in lib.rs, tower ServiceExt, app.clone().oneshot(request). A helper that returns status, headers and JSON.')
K.must('Cases', 'A table with names, the last good and the first bad value, failures collected. See it red once.')
K.must('Fakes', 'A trait at the border to foreign services. The fake records calls and can be broken or slow.')
K.must('Database', '#[sqlx::test(fixtures("..."))] with a PgPool argument: a new database for each test. Ask the tables after the request.')
K.must('Time and CI', 'tokio::time with start_paused and advance. No sleeping. fmt, clippy, test for each change, with a PostgreSQL container.')

T = K.topic(
    slug='rs-axum-test', topic='rs-axum-test', step=(2, 'Prove it and ship it', 'rs-ax2', 'Tests that find real mistakes, and everything a service needs on a server.', 'Advanced'),
    title='Testing an Axum service: requests, a real database, races and time', short='Testing Axum', badge='A.4', minutes=95,
    lead='Put a net under the library. Send requests into the service without a network, look for mistakes at the edges, let a stand-in play the broken mail provider, give each test its own PostgreSQL, turn the clock by hand, and break the code on purpose to hear the alarm.',
    desc='Testing Axum 0.8: tower ServiceExt oneshot, lib.rs and main.rs, tests folder, tokio::test, table tests, boundary values, fake Mailer trait, wiremock, mockall, sqlx::test, fixtures, isolated databases, race test, start_paused, advance, tokio test-util, flaky tests, mutation testing, cargo mutants, GitHub Actions, PostgreSQL service container, clippy, SQLX_OFFLINE',
    summary='oneshot, table tests, fakes, sqlx::test, a stopped clock, and CI.',
    keywords=['testing', 'oneshot', 'sqlx::test', 'fixtures', 'start_paused', 'CI', 'flaky'],
    recap='<p>The smallest test that sees the mistake, real SQL in a clean database, a clock that obeys, and an alarm that you have heard once.</p>',
    added='2026-12-26')
