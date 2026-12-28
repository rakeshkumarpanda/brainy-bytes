"""The Rust sources of the library service from chapter A.3 on. The chapters on logins, tests and production share them."""
SERVE = '''
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await?;'''

M1 = '''
CREATE TABLE books (
    id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title  text NOT NULL UNIQUE,
    copies int  NOT NULL CHECK (copies >= 0)
);
'''
M2 = '''
CREATE TABLE loans (
    id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    book_id bigint NOT NULL REFERENCES books (id),
    member  text   NOT NULL,
    due     date   NOT NULL
);
CREATE INDEX loans_book_idx ON loans (book_id);
'''
M3 = '''
CREATE TABLE members (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name     text NOT NULL UNIQUE,
    password text NOT NULL,                        -- the Argon2 text, never the password
    role     text NOT NULL DEFAULT 'member' CHECK (role IN ('member', 'librarian'))
);
CREATE TABLE sessions (
    token_hash bytea PRIMARY KEY,                  -- SHA-256 of the token in the cookie
    member_id  bigint NOT NULL REFERENCES members (id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);
'''
MIG = {'migrations/20261201090000_books.sql': M1, 'migrations/20261202090000_loans.sql': M2, 'migrations/20261203090000_members.sql': M3}

HASH = '''
use std::time::Instant;

use argon2::{Argon2, Params, PasswordHasher, PasswordVerifier, password_hash::PasswordHash};
use sha2::{Digest, Sha256};

fn main() {
    let password = b"correct horse";
    let argon = Argon2::default();

    let a = argon.hash_password(password).unwrap().to_string();
    let b = argon.hash_password(password).unwrap().to_string();
    println!("first : {a}");
    println!("second: {b}");
    println!("the same text: {}", a == b);

    for guess in ["correct horse", "Correct horse"] {
        let stored = PasswordHash::new(&a).unwrap();
        println!("{guess:?} fits: {}", argon.verify_password(guess.as_bytes(), &stored).is_ok());
    }

    let start = Instant::now();
    for i in 0..100_000u32 {
        std::hint::black_box(Sha256::digest(i.to_le_bytes()));
    }
    let sha = start.elapsed().as_nanos() / 100_000;
    let start = Instant::now();
    for _ in 0..10 {
        argon.verify_password(password, &PasswordHash::new(&a).unwrap()).unwrap();
    }
    let slow = start.elapsed().as_nanos() / 10;
    let p = Params::default();
    println!("argon2id: {} KiB of memory, {} rounds, {} lane", p.m_cost(), p.t_cost(), p.p_cost());
    println!("sha-256 : {sha} ns for one guess");
    println!("argon2id: {} ms for one guess, {} times slower", slow / 1_000_000, slow / sha);
}
'''
HASH = HASH.replace('password_hash::PasswordHash}', 'password_hash::phc::PasswordHash}')

TIMING = '''
use std::{collections::HashMap, time::Instant};

use argon2::{Argon2, PasswordHasher, PasswordVerifier, password_hash::phc::PasswordHash};

struct Door {
    members: HashMap<&'static str, String>, // name -> stored Argon2 text
    dummy: String,                          // the hash of a password that nobody has
}

fn fits(password: &str, stored: &str) -> bool {
    let stored = PasswordHash::new(stored).unwrap();
    Argon2::default().verify_password(password.as_bytes(), &stored).is_ok()
}

impl Door {
    /// Leaves early when the name is unknown. Correct, and it talks too much.
    fn hasty(&self, name: &str, password: &str) -> bool {
        match self.members.get(name) {
            Some(stored) => fits(password, stored),
            None => false,
        }
    }

    /// Does the same work for every name.
    fn even(&self, name: &str, password: &str) -> bool {
        let stored = self.members.get(name);
        let ok = fits(password, stored.unwrap_or(&self.dummy));
        ok && stored.is_some()
    }
}

fn main() {
    let hash = |p: &str| Argon2::default().hash_password(p.as_bytes()).unwrap().to_string();
    let door = Door { members: HashMap::from([("asha", hash("correct horse"))]), dummy: hash("nobody has this one") };

    for (way, check) in [("hasty", Door::hasty as fn(&Door, &str, &str) -> bool), ("even ", Door::even)] {
        for name in ["asha", "zoe"] {
            let start = Instant::now();
            let mut ok = false;
            for _ in 0..20 {
                ok |= check(&door, name, "wrong guess");
            }
            println!("{way} {name:4} let in: {ok}, {:5.1} ms", start.elapsed().as_secs_f64() * 1000.0 / 20.0);
        }
    }
}
'''

ERR = '''
use axum::{Json, http::{StatusCode, header::RETRY_AFTER}, response::{IntoResponse, Response}};
use serde_json::json;

#[allow(dead_code)] // the last two lessons use the rest
pub enum AppError {
    NotLoggedIn,
    WrongLogin,
    NotAllowed,
    NotFound,
    Conflict(&'static str),
    Invalid(&'static str),
    TooMany { seconds: u64 },
    Busy,
    Internal(String),
}

impl From<sqlx::Error> for AppError {
    fn from(e: sqlx::Error) -> Self {
        match &e {
            sqlx::Error::RowNotFound => AppError::NotFound,
            sqlx::Error::PoolTimedOut => AppError::Busy,
            sqlx::Error::Database(d) if d.is_unique_violation() => AppError::Conflict("this name is taken"),
            _ => AppError::Internal(e.to_string()),
        }
    }
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let (status, message) = match &self {
            AppError::NotLoggedIn => (StatusCode::UNAUTHORIZED, "please log in"),
            AppError::WrongLogin => (StatusCode::UNAUTHORIZED, "name or password is wrong"),
            AppError::NotAllowed => (StatusCode::FORBIDDEN, "you may not do this"),
            AppError::NotFound => (StatusCode::NOT_FOUND, "not found"),
            AppError::Conflict(m) => (StatusCode::CONFLICT, *m),
            AppError::Invalid(m) => (StatusCode::UNPROCESSABLE_ENTITY, *m),
            AppError::TooMany { .. } => (StatusCode::TOO_MANY_REQUESTS, "too many attempts, wait a little"),
            AppError::Busy => (StatusCode::SERVICE_UNAVAILABLE, "too busy, try again soon"),
            AppError::Internal(detail) => {
                tracing::error!("internal: {detail}");
                (StatusCode::INTERNAL_SERVER_ERROR, "something went wrong on our side")
            }
        };
        let mut res = (status, Json(json!({ "error": message }))).into_response();
        if let AppError::TooMany { seconds } = self {
            res.headers_mut().insert(RETRY_AFTER, seconds.into());
        }
        res
    }
}
'''

PASSWORD = '''
use std::{sync::Arc, time::Duration};

use argon2::{Argon2, PasswordHasher, PasswordVerifier, password_hash::phc::PasswordHash};
use tokio::{sync::Semaphore, task::spawn_blocking, time::timeout};

use crate::error::AppError;

/// Slow on purpose, so it runs on blocking threads, and only a few at a time.
#[derive(Clone)]
pub struct Passwords {
    gate: Arc<Semaphore>,
    dummy: Arc<str>,
}

fn hash_now(password: &str) -> String {
    Argon2::default().hash_password(password.as_bytes()).expect("the default settings are valid").to_string()
}

impl Passwords {
    pub fn new(at_once: usize) -> Self {
        Passwords { gate: Arc::new(Semaphore::new(at_once)), dummy: hash_now("nobody has this one").into() }
    }

    async fn work<T: Send + 'static>(&self, f: impl FnOnce() -> T + Send + 'static) -> Result<T, AppError> {
        let wait = self.gate.clone().acquire_owned();
        let permit = timeout(Duration::from_secs(2), wait).await.map_err(|_| AppError::Busy)?;
        spawn_blocking(move || {
            let _permit = permit; // free again when the hash is ready, even if the client has left
            f()
        })
        .await
        .map_err(|e| AppError::Internal(e.to_string()))
    }

    pub async fn hash(&self, password: String) -> Result<String, AppError> {
        self.work(move || hash_now(&password)).await
    }

    /// Checks a password. Without a stored hash it does the same work and says no.
    pub async fn fits(&self, password: String, stored: Option<String>) -> Result<bool, AppError> {
        let known = stored.is_some();
        let text = stored.unwrap_or_else(|| self.dummy.to_string());
        let ok = self
            .work(move || {
                PasswordHash::new(&text).is_ok_and(|h| Argon2::default().verify_password(password.as_bytes(), &h).is_ok())
            })
            .await?;
        Ok(ok && known)
    }
}
'''

SESSION = '''
use axum_extra::extract::cookie::{Cookie, CookieJar, SameSite};
use sha2::{Digest, Sha256};
use sqlx::PgPool;

use crate::error::AppError;

const NAME: &str = "__Host-session";
const DAYS: i32 = 14;

fn new_token() -> Result<String, AppError> {
    let mut bytes = [0u8; 32];
    getrandom::fill(&mut bytes).map_err(|e| AppError::Internal(e.to_string()))?;
    Ok(bytes.iter().map(|b| format!("{b:02x}")).collect())
}

fn hash(token: &str) -> Vec<u8> {
    Sha256::digest(token).to_vec()
}

/// Makes a session for a member and puts its token into a cookie.
pub async fn open(db: &PgPool, jar: CookieJar, member: i64) -> Result<CookieJar, AppError> {
    let token = new_token()?;
    sqlx::query!(
        "INSERT INTO sessions (token_hash, member_id, expires_at) VALUES ($1, $2, now() + make_interval(days => $3))",
        hash(&token), member, DAYS
    )
    .execute(db)
    .await?;
    let cookie = Cookie::build((NAME, token))
        .path("/")
        .http_only(true)
        .secure(true)
        .same_site(SameSite::Lax);
    Ok(jar.add(cookie))
}

/// The id of the member to whom this cookie belongs, if the session is still good.
pub async fn member_id(db: &PgPool, jar: &CookieJar) -> Result<Option<i64>, AppError> {
    let Some(cookie) = jar.get(NAME) else { return Ok(None) };
    let id = sqlx::query_scalar!(
        "SELECT member_id FROM sessions WHERE token_hash = $1 AND expires_at > now()",
        hash(cookie.value())
    )
    .fetch_optional(db)
    .await?;
    Ok(id)
}

/// Deletes the session in the database. Taking away the cookie alone would not be enough.
pub async fn close(db: &PgPool, jar: CookieJar) -> Result<CookieJar, AppError> {
    if let Some(cookie) = jar.get(NAME) {
        sqlx::query!("DELETE FROM sessions WHERE token_hash = $1", hash(cookie.value())).execute(db).await?;
    }
    Ok(jar.remove(Cookie::build(NAME).path("/").secure(true)))
}
'''

SESSION_MAIN = '''
mod error;
mod password;
mod session;

use axum::{Json, Router, extract::{FromRef, State}, http::StatusCode, routing::{get, post}};
use axum_extra::extract::cookie::CookieJar;
use error::AppError;
use password::Passwords;
use serde::Deserialize;
use sqlx::PgPool;
use tower_http::csrf::CsrfLayer;

#[derive(Clone, FromRef)]
struct App {
    db: PgPool,
    passwords: Passwords,
}

#[derive(Deserialize)]
struct Login {
    name: String,
    password: String,
}

async fn register(State(app): State<App>, Json(l): Json<Login>) -> Result<StatusCode, AppError> {
    if !(12..=200).contains(&l.password.chars().count()) {
        return Err(AppError::Invalid("the password needs 12 to 200 characters"));
    }
    let hash = app.passwords.hash(l.password).await?;
    sqlx::query!("INSERT INTO members (name, password) VALUES ($1, $2)", l.name, hash).execute(&app.db).await?;
    Ok(StatusCode::CREATED)
}

async fn login(State(app): State<App>, jar: CookieJar, Json(l): Json<Login>) -> Result<(StatusCode, CookieJar), AppError> {
    let row = sqlx::query!("SELECT id, password FROM members WHERE name = $1", l.name).fetch_optional(&app.db).await?;
    let (id, stored) = row.map(|r| (r.id, r.password)).unzip();
    let fits = app.passwords.fits(l.password, stored).await?;
    match id {
        Some(id) if fits => Ok((StatusCode::NO_CONTENT, session::open(&app.db, jar, id).await?)),
        _ => Err(AppError::WrongLogin), // the same answer for a wrong name and a wrong password
    }
}

async fn logout(State(app): State<App>, jar: CookieJar) -> Result<(StatusCode, CookieJar), AppError> {
    Ok((StatusCode::NO_CONTENT, session::close(&app.db, jar).await?))
}

async fn me(State(app): State<App>, jar: CookieJar) -> Result<String, AppError> {
    let id = session::member_id(&app.db, &jar).await?.ok_or(AppError::NotLoggedIn)?;
    Ok(sqlx::query_scalar!("SELECT name FROM members WHERE id = $1", id).fetch_one(&app.db).await?)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt().without_time().with_target(false).init();
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;
    let app = Router::new()
        .route("/members", post(register))
        .route("/login", post(login))
        .route("/logout", post(logout))
        .route("/me", get(me))
        .layer(CsrfLayer::new())
        .with_state(App { db, passwords: Passwords::new(2) });''' + SERVE + '''
    axum::serve(listener, app).await?;
    Ok(())
}
'''

JWT = '''
use jsonwebtoken::{Algorithm, DecodingKey, EncodingKey, Header, Validation, decode, encode, get_current_timestamp};
use serde::{Deserialize, Serialize};
use serde_json::json;

#[derive(Debug, Serialize, Deserialize)]
struct Claims {
    sub: String,  // who: the id of the member
    role: String,
    aud: String,  // for which service this token is meant
    exp: u64,     // seconds since 1970, after that it is worth nothing
}

const SECRET: &[u8] = b"only for this page: take 32 random bytes from the environment";

fn make(sub: &str, role: &str, seconds: i64) -> String {
    let exp = get_current_timestamp().saturating_add_signed(seconds);
    let claims = Claims { sub: sub.into(), role: role.into(), aud: "library".into(), exp };
    encode(&Header::new(Algorithm::HS256), &claims, &EncodingKey::from_secret(SECRET).unwrap()).unwrap()
}

fn check(token: &str) -> Result<Claims, jsonwebtoken::errors::Error> {
    let mut rules = Validation::new(Algorithm::HS256); // the server decides, not the token
    rules.set_audience(&["library"]);
    rules.set_required_spec_claims(&["exp", "aud"]);
    rules.leeway = 10; // two clocks never agree completely
    Ok(decode::<Claims>(token, &DecodingKey::from_secret(SECRET)?, &rules)?.claims)
}

fn b64(text: &str) -> String {
    use std::fmt::Write;
    const ABC: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    let mut out = String::new();
    for c in text.as_bytes().chunks(3) {
        let n = c.iter().fold(0u32, |n, b| n << 8 | *b as u32) << (8 * (3 - c.len()));
        for i in 0..=c.len() {
            write!(out, "{}", ABC[(n >> (18 - 6 * i) & 63) as usize] as char).unwrap();
        }
    }
    out
}

fn say(what: &str, token: &str) {
    match check(token) {
        Ok(c) => println!("{what:26} accepted: member {}, role {}", c.sub, c.role),
        Err(e) => println!("{what:26} refused: {e}"),
    }
}

fn main() {
    let good = make("7", "member", 900);
    let [head, body, sig] = good.split('.').collect::<Vec<_>>()[..] else { unreachable!() };
    println!("head      {head}\\nbody      {body}\\nsignature {sig}\\n");

    // anybody can read the body, no secret needed
    let open = jsonwebtoken::dangerous::insecure_decode::<serde_json::Value>(&good).unwrap();
    println!("the body says role = {}\\n", open.claims["role"]);

    say("as it was made", &good);
    let changed = json!({"sub": "7", "role": "librarian", "aud": "library", "exp": 4_000_000_000u64}).to_string();
    say("role changed by the member", &format!("{head}.{}.{sig}", b64(&changed)));
    say("head says alg none", &format!("{}.{}.", b64(r#"{"alg":"none","typ":"JWT"}"#), b64(&changed)));
    say("head says HS512", &format!("{}.{body}.{sig}", b64(r#"{"alg":"HS512","typ":"JWT"}"#)));
    say("ended 5 seconds ago", &make("7", "member", -5));
    say("ended 15 minutes ago", &make("7", "member", -900));
}
'''

MEMBER = '''
use std::ops::Deref;

use axum::{extract::FromRequestParts, http::request::Parts};
use axum_extra::extract::cookie::CookieJar;

use crate::{App, error::AppError, session};

/// Somebody who is logged in. A handler that takes a Member cannot be reached by strangers.
#[derive(Debug, Clone)]
pub struct Member {
    pub name: String,
    pub role: String,
}

impl FromRequestParts<App> for Member {
    type Rejection = AppError;

    async fn from_request_parts(parts: &mut Parts, app: &App) -> Result<Self, AppError> {
        let jar = CookieJar::from_headers(&parts.headers);
        let id = session::member_id(&app.db, &jar).await?.ok_or(AppError::NotLoggedIn)?;
        let m = sqlx::query_as!(Member, "SELECT name, role FROM members WHERE id = $1", id).fetch_one(&app.db).await?;
        Ok(m)
    }
}

/// A member who works here.
pub struct Librarian(Member);

impl FromRequestParts<App> for Librarian {
    type Rejection = AppError;

    async fn from_request_parts(parts: &mut Parts, app: &App) -> Result<Self, AppError> {
        let member = Member::from_request_parts(parts, app).await?;
        if member.role == "librarian" { Ok(Librarian(member)) } else { Err(AppError::NotAllowed) }
    }
}

impl Deref for Librarian {
    type Target = Member;
    fn deref(&self) -> &Member {
        &self.0
    }
}
'''

LOANS = '''
use axum::{Json, extract::{Path, State}, http::StatusCode};
use serde::{Deserialize, Serialize};
use sqlx::PgPool;

use crate::{error::AppError, member::{Librarian, Member}};

#[derive(Serialize)]
pub struct Loan {
    id: i64,
    title: String,
    member: String,
}

#[derive(Deserialize)]
pub struct NewBook {
    title: String,
    copies: i32,
}

pub async fn add_book(who: Librarian, State(db): State<PgPool>, Json(b): Json<NewBook>) -> Result<StatusCode, AppError> {
    sqlx::query!("INSERT INTO books (title, copies) VALUES ($1, $2)", b.title, b.copies).execute(&db).await?;
    tracing::info!(by = who.name, title = b.title, "new book");
    Ok(StatusCode::CREATED)
}

/// Who borrows is never a field of the form. It comes from the session.
pub async fn lend(me: Member, State(db): State<PgPool>, Path(book): Path<i64>) -> Result<(StatusCode, Json<i64>), AppError> {
    let mut tx = db.begin().await?;
    let n = sqlx::query!("UPDATE books SET copies = copies - 1 WHERE id = $1 AND copies > 0", book).execute(&mut *tx).await?;
    if n.rows_affected() == 0 {
        return Err(AppError::Conflict("no copy is free"));
    }
    let id = sqlx::query_scalar!(
        "INSERT INTO loans (book_id, member, due) VALUES ($1, $2, current_date + 14) RETURNING id", book, me.name
    )
    .fetch_one(&mut *tx)
    .await?;
    tx.commit().await?;
    Ok((StatusCode::CREATED, Json(id)))
}

/// One loan. The condition on the owner is part of the query.
pub async fn one(me: Member, State(db): State<PgPool>, Path(id): Path<i64>) -> Result<Json<Loan>, AppError> {
    let staff = me.role == "librarian";
    let loan = sqlx::query_as!(
        Loan,
        "SELECT l.id, b.title, l.member FROM loans l JOIN books b ON b.id = l.book_id WHERE l.id = $1 AND (l.member = $2 OR $3)",
        id, me.name, staff
    )
    .fetch_one(&db)
    .await?;
    Ok(Json(loan))
}
'''

LIMIT = '''
use std::{collections::HashMap, sync::{Arc, Mutex}, time::{Duration, Instant}};

use crate::error::AppError;

const TRIES: u32 = 5;
const WINDOW: Duration = Duration::from_secs(60);

/// Counts failed logins for each name, inside this process only.
#[derive(Clone, Default)]
pub struct Limiter(Arc<Mutex<HashMap<String, (u32, Instant)>>>);

impl Limiter {
    /// Takes one try. Too many in the last minute: says how long to wait.
    pub fn take(&self, name: &str) -> Result<(), AppError> {
        let now = Instant::now();
        let mut map = self.0.lock().unwrap();
        map.retain(|_, (_, start)| now - *start < WINDOW); // old entries go, so the map cannot grow for ever
        let (tries, start) = map.entry(name.to_lowercase()).or_insert((0, now));
        if *tries >= TRIES {
            let left = WINDOW - (now - *start);
            return Err(AppError::TooMany { seconds: left.as_secs() + 1 });
        }
        *tries += 1;
        Ok(())
    }

    /// The login worked, so the count starts anew.
    pub fn clear(&self, name: &str) {
        self.0.lock().unwrap().remove(&name.to_lowercase());
    }
}
'''

FULL_MAIN = SESSION_MAIN.replace('mod error;\nmod password;', 'mod error;\nmod limit;\nmod loans;\nmod member;\nmod password;') \
  .replace('use error::AppError;\n', 'use error::AppError;\nuse limit::Limiter;\nuse member::Member;\n') \
  .replace('    passwords: Passwords,\n}', '    passwords: Passwords,\n    limiter: Limiter,\n}') \
  .replace('''-> Result<(StatusCode, CookieJar), AppError> {
    let row =''', '''-> Result<(StatusCode, CookieJar), AppError> {
    app.limiter.take(&l.name)?; // before the slow part
    let row =''') \
  .replace('''        Some(id) if fits => Ok((StatusCode::NO_CONTENT, session::open(&app.db, jar, id).await?)),
''', '''        Some(id) if fits => {
            app.limiter.clear(&l.name);
            Ok((StatusCode::NO_CONTENT, session::open(&app.db, jar, id).await?))
        }
''') \
  .replace('''async fn me(State(app): State<App>, jar: CookieJar) -> Result<String, AppError> {
    let id = session::member_id(&app.db, &jar).await?.ok_or(AppError::NotLoggedIn)?;
    Ok(sqlx::query_scalar!("SELECT name FROM members WHERE id = $1", id).fetch_one(&app.db).await?)
}''', '''async fn me(me: Member) -> String {
    format!("{}, {}", me.name, me.role)
}''') \
  .replace('''        .layer(CsrfLayer''', '''        .route("/books", post(loans::add_book))
        .route("/books/{id}/loans", post(loans::lend))
        .route("/loans/{id}", get(loans::one))
        .layer(CsrfLayer''') \
  .replace('Passwords::new(2) }', 'Passwords::new(2), limiter: Limiter::default() }')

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
