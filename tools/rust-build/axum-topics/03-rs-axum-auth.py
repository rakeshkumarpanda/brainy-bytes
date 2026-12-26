# Axum in production A.3: passwords, sessions, tokens and permissions. Defence only. Checked against argon2 0.6.0
# (Argon2id, m=19456 t=2 p=1), axum-extra 0.12.7 CookieJar, tower-http 0.7.1 csrf (Origin and Sec-Fetch-Site),
# jsonwebtoken 12.0.0 (Validation, leeway 60 by default, dangerous module), getrandom 0.4.4, sha2 0.11.3, and the OWASP
# Password Storage Cheat Sheet. Stories: Facebook, 21 March 2019, and Tim McLean on JWT libraries, 2015.
from cvkit import ladder, table, viz, eq
from coreaikit import recap
from pykit import grow
from rskit import RKit, chapter, files, show, lab
from axumkit import prog, serve, story, fill, spread, at

chapter('rs-axum-auth')
K = RKit()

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


def F(main, **more):
    return dict(MIG, **{'src/main.rs': main}, **more)


def login(who):
    return {'m': 'POST', 'path': '/login', 'json': who, 'jar': True}


A = {'name': 'asha', 'password': 'correct horse battery'}
R = {'name': 'ravi', 'password': 'yellow bicycle rain'}
ME = {'name': 'meera', 'password': 'the quiet reading room'}
SF = {'src/error.rs': ERR, 'src/password.rs': PASSWORD, 'src/session.rs': SESSION}
FULL = F(FULL_MAIN, **SF, **{'src/member.rs': MEMBER, 'src/loans.rs': LOANS, 'src/limit.rs': LIMIT})

K.lesson('why', 'Who are you, and may you do this', fill('''
<p>At the desk of the library stands a girl of about ten. She says that she is Mrs Karim, that she would like to extend her loans, and please also to see the letter about the fine. The librarian smiles and asks for the card. Then she looks at it, and there are two separate questions in her mind. Is this person really the one on the card? And may the person on the card see this letter?</p>
<p>Our service asks neither. In the last chapter anybody could write <code>"member": "asha"</code> into the form and borrow a book as Asha. The first question has the long name <b>authentication</b>: finding out who somebody is. The second is <b>authorization</b>: deciding what this person may do. They sound alike and are often mixed up, so remember them by the two questions. The librarian has one advantage over us. She sees a face. A server sees only text, and every text can be typed by anybody.</p>
<h3>What the server can go by</h3>
<p>If a face is not available, something else must take its place. The classic answer is a secret that only the person knows, a <b>password</b>. It has a weakness that shapes this whole chapter: to check a secret, we have to keep something about it, and what we keep can be stolen.</p>
<p>The second weakness is comfort. Nobody types a password for every click. So after the login the server hands out something like a cloakroom ticket, and from then on the browser shows the ticket with every request. Now there are two things to protect, the password and the ticket. Most of the work in this chapter is about the moment in which one of them falls into the wrong hands, and about making this moment as harmless as possible.</p>
<h3>The path of one login</h3>
<p>It helps to see the whole way once before the details. Asha sends her name and her password over an encrypted connection. The server looks for the row of Asha and finds a text that was computed from her password long ago. It repeats the computation with what she has sent and compares. If it fits, the server makes a random ticket, writes a note about it into a table, and sends the ticket to her browser. With each later request the browser shows the ticket, the server looks into the table and knows that this is Asha. Then it asks the second question, whether Asha may do what she wants.</p>
<p>Each step has a cheap version that works in a demo and hurts later. Here they are next to each other, and each line of the table is one lesson.</p>
[[table]]
<p>One mistake is worth naming right away, because beginners make it in good faith. They let the browser remember the name and send it along, in a cookie or a hidden field. That works on the first day. But the browser belongs to the visitor, and everything in it can be changed in half a minute with the tools that every browser contains. The server may believe only what it can check itself.</p>
<h3>What we add to the library</h3>
<p>There is a new migration. It makes a table for the members and one for the tickets, which are called <b>sessions</b>. Read the comments beside the two columns, since they say what is not in there.</p>
[[sql]]
<p>The column <code>password</code> has a dangerous name for a harmless content. It holds the result of a computation from which nobody can calculate back. The column <code>token_hash</code> follows the same idea for the tickets. If somebody steals the whole database tonight, he finds no password and no ticket in it. We cannot promise that nobody will ever steal it. We can decide today what he would hold in his hands.</p>
[[story]]
<p>Notice what happened there. No attacker was needed. The passwords were written into log files by programs that wrote down everything they saw. Whoever builds a login therefore has a second duty: the password must not appear in a log, in an error message, or in a trace. In Rust a small habit helps. Do not derive <code>Debug</code> for the struct with the login form. Then nobody can print it by accident, since the line does not compile.</p>
<h3>Should you build this at all</h3>
<p>It is a fair question. There are services and programs that do the login for you, and with <b>passkeys</b> there are logins without any password, in which the device of the person proves that it holds a key. If your company already has a login for its staff, use that one. A login of your own means that you also own the forgotten passwords, the mails for the reset, and the attacks at three in the morning.</p>
<p>Learn it all the same. You will meet sessions, tokens and roles in every service, whoever made the login. And the second question, may this person do it, can never be bought. No outside service knows that a loan of Asha is not for the eyes of Ravi.</p>
<p>A word about the limits of the chapter. Everything here is about defence, with common and well tested building blocks. We combine them and never invent our own cryptography, because a home made cipher looks fine to its maker until the day it is broken. A chapter in System Design named after authentication shows the same subject for a system of many services. You do not need it here.</p>
<p>What to keep in mind: the server asks two questions, in this order, and it asks them anew for every single request. Nothing that arrives in a form can answer the first one.</p>
''', table=table(['Step', 'The cheap version', 'What this chapter does'], [['Store a password', 'as text', 'Argon2id, a slow hash with a salt'], ['Check a login', 'leave early for unknown names', 'the same words and the same time'], ['Remember the person', 'the name in a cookie', 'a random token with a row in a table'], ['Ask who it is', 'in each handler, if nobody forgets', 'an extractor named Member'], ['Ask what is allowed', 'hide the button', 'roles, and the owner inside the query'], ['Stop guessing', 'nothing', 'a limit on attempts']]),
 sql=show('migrations/20261203090000_members.sql', M3.strip(), at(M3.strip(), {'    password text': 'A text such as $argon2id$v=19$m=19456. The next lesson takes it apart.', 'role     text': 'Two roles are enough for us. CHECK keeps typing mistakes out.', 'token_hash bytea': 'Not the ticket itself, only its hash.', 'ON DELETE CASCADE': 'When a member is deleted, the sessions go with the row.'}), 'sql'),
 story=story('Facebook finds passwords in its own logs', '21 March 2019, Facebook', '<p>In a routine review in January the security team found that some passwords had been stored in readable form in internal systems. Employees could have read them. The company expected to notify hundreds of millions of people who used Facebook Lite, and tens of millions of other Facebook users. It found no sign that somebody had misused them. The login itself stored passwords in the right way, as slow hashes with a salt. The readable copies had appeared beside it.</p>', 'https://about.fb.com/news/2019/03/keeping-passwords-secure/')),
 kw=['authentication', 'authorization', 'password', 'session', 'passkey', 'Facebook', 'Debug', 'logs', 'members table'])

K.lesson('hash', 'Keep a password without knowing it', fill('''
<p>A baker can check whether a cake was made after her recipe. She bakes it again and compares the two. But from the finished cake nobody can take the eggs back out. It goes in one direction only.</p>
<p>A <b>hash function</b> is such a kitchen for data. It takes any text and makes a code of fixed length from it. The same text always gives the same code, and there is no way back. So the service stores the code and not the password. At the login it bakes again and compares. The picture has one flaw, and it matters. Two cakes of the same recipe differ a little. Two hashes of the same password are exactly equal, and a thief will use that.</p>
<h3>Why a good hash can still be the wrong one</h3>
<p>The best known hash functions, such as SHA-256, were built to be fast. They check downloads and sign documents, and there speed is a virtue. For passwords it is the opposite. A thief does not calculate backwards. He guesses forwards: he takes a list of common passwords, hashes each one, and looks for the result in the stolen table.</p>
<p>Let us do the calculation. A password of 8 small letters has 26 choices for each place, together about 209 billion. A single graphics card tries many billion SHA-256 hashes in a second. If we say ten billion, all passwords of this kind are tried after 21 seconds. Now suppose that one guess takes 15 milliseconds. Then the same work takes about 99 years on one processor core. The mathematics of the function did not get better. It only got slow, and slow on purpose is the whole point.</p>
[[viz]]
<p>The animation shows the second problem. With a fast hash and no extra step, Asha and Ravi have the same code in the table because they chose the same password. The thief sees this at a glance, and one lucky guess opens both. He can also prepare a list of a billion hashes once and use it against every website in the world.</p>
<p>The remedy is a <b>salt</b>. It is a short random text, new for each member, that is mixed into the password before hashing. It is stored next to the hash and is no secret. With it, equal passwords give different codes, a prepared list is worthless, and each guess tests one row only.</p>
<h3>Argon2id in Rust</h3>
<p>The function we use is <b>Argon2id</b>. It won an open competition for password hashing in 2015, and the security organisation OWASP recommends it first. Besides time it also needs memory, 19 MiB for each guess. A graphics card has thousands of small calculators but not thousands of times 19 MiB, so it loses most of its advantage. The crate <code>argon2</code> chooses good settings by itself.</p>
[[hash]]
<p>The two long lines belong to the same password, and they are different. The salt did this. Take the first one apart at the dollar signs. First comes the name of the function, then its version 19, then the settings: <code>m=19456</code> is the memory in KiB, <code>t=2</code> the number of rounds, and <code>p=1</code> the number of lanes. After that comes the salt, and then the hash. Everything that is needed for checking stands in one text, so one column in the table is enough. When you choose stronger settings next year, the old rows remain readable, because each row carries its own.</p>
<p>The check knows only right and wrong. "Correct horse" with a capital letter does not fit, and there is no such thing as nearly right. The last lines compare the prices. One SHA-256 took some tens of nanoseconds. One Argon2id took about 15 milliseconds, more than a hundred thousand times as long. For the person at the login this is nothing. For somebody with a list of a billion guesses it is the end of the plan.</p>
<h3>Slow work in a service that must not block</h3>
<p>Here the last lesson of the first chapter returns. Fifteen milliseconds of pure calculation between two awaits hold up a worker thread, and with it all other requests on it. So the hash belongs into <code>spawn_blocking</code>. But that is not enough. There can be up to 512 blocking threads, and 512 hashes at the same time need almost 10 GB of memory. Someone who sends many logins would bring down the service without guessing a single password.</p>
[[file]]
<p>The <b>semaphore</b> in this file is a box with a fixed number of permits. Whoever wants to hash takes one out and puts it back afterwards, and if the box is empty he waits. After two seconds of waiting the answer is 503. Look at where the permit is. It moves into the closure, so it is given back when the calculation ends. If it stayed outside, a client that hangs up would free the place while the hash still runs, and the limit would no longer be one.</p>
<p>How many permits? One hash uses one processor core fully. On a machine with 4 cores 2 permits leave room for all other requests. That gives about 2 times 66, so around 130 logins per second, which is more than nearly any service needs.</p>
<h3>Settings, and what does not help</h3>
<p>Choose the settings by a measurement on your own server. OWASP names 19 MiB, 2 rounds and 1 lane as a minimum, and says that one hash should take less than a second. Many teams aim at 50 to 200 milliseconds. A debug build without optimisation is many times slower, so our Cargo.toml tells the compiler to optimise this crate always. Without that you would measure nonsense.</p>
<p>Two popular ideas do not help. One is to hash twice with SHA-256, or a thousand times in a loop of your own. It uses no memory, so it stays cheap for graphics cards. The other is to demand a capital letter, a digit and a sign. People then write <code>Password1!</code>, and all lists contain it. A minimum length helps much more, and so does a check against a list of known passwords.</p>
<p>In the end the service can say whether a password is right and cannot say what it is. That is why an honest website never sends you your old password by mail. It does not have it.</p>
''', viz=viz('axvhash'),
 hash=prog('hash', {'src/main.rs': HASH}, ['cargo run --release -q'], notes={'src/main.rs': {'let a = argon.hash_password': 'Makes a random salt by itself. The result is one text.', 'PasswordHash::new(&a).unwrap();': 'Reads settings, salt and hash out of the stored text.', 'argon.verify_password(guess': 'Hashes the guess with the same salt and settings, then compares.', 'std::hint::black_box': 'Keeps the compiler from leaving out work whose result nobody uses.'}}, title='The same password twice, and the price of a guess'),
 file=show('src/password.rs', PASSWORD.strip(), at(PASSWORD.strip(), {'    gate: Arc': 'One box of permits for the whole service.', '    dummy: Arc': 'The hash of a password that nobody has. The next lesson needs it.', 'let permit = timeout': 'Waits for a permit, at most two seconds.', 'let _permit = permit': 'The permit lives as long as the calculation.', 'let text = stored.unwrap_or_else': 'With an unknown name the work is the same.'}))),
 kw=['hash', 'SHA-256', 'salt', 'Argon2id', 'PHC string', 'spawn_blocking', 'Semaphore', 'OWASP', 'password length'])

K.lesson('login', 'A login that does not gossip', fill('''
<p>Somebody rings at a house and asks for Zoe. A child opens and says at once that no Zoe lives here. The next day he asks for Asha. The child says that she cannot come to the door now, and it takes a minute to say so. Nobody has told the stranger who lives in the house. He knows it anyway.</p>
<p>A login can give away the same thing. Whether somebody is a member of a library may seem harmless. For a clinic, a dating site or a party it is not. And even for a library the answer is worth money to a thief, because he can check a long list of mail addresses and then spend his guesses only on those that exist. The comparison with the door is quite exact here. The one difference is that a program can ring a thousand times a minute and never gets tired.</p>
<h3>Two different sentences</h3>
<p>The first leak is in the words. "Unknown name" and "wrong password" are helpful for an honest person who has mistyped her name. They also answer the stranger's question. So a good login has one sentence for both, "name or password is wrong", and one status, 401. This status means that the server does not know who you are.</p>
<p>The next place is the registration. "This name is taken" tells the same story, and for a public name you cannot avoid it. When people sign up with a mail address, there is a better way. The page always says that a mail is on its way, and the mail contains either a link for a new account or the hint that one exists already. The same holds for the page for forgotten passwords.</p>
<h3>Two different times</h3>
<p>The second leak is quieter. Look at the natural way to write the check: find the row, and if there is none, return. If there is one, calculate the hash. The first path takes a millisecond, the second takes sixteen.</p>
[[viz]]
<p>In the animation the two answers have the same words. Only the clock differs, and that is enough. A single measurement over the internet is noisy, since the network varies by more than a few milliseconds. But with ten attempts per name the average is clear. An attack that reads secrets from the duration of an answer is called a <b>timing attack</b>.</p>
<p>The cure is to do the same work in both cases. When the service starts, it makes one hash of a password that nobody has. If the name is unknown, the check runs against this dummy, takes just as long, and is thrown away. Here is the measurement of both ways.</p>
[[timing]]
<p>The hasty way needs about 15 ms for Asha and nothing measurable for Zoe. The even way needs the same time for both. In no case was anybody let in, since the guess was wrong each time. Look at the last line of <code>even</code>. The result is true only if the hash fits and the name exists. Without the second half, somebody who finds the dummy password could log in as nobody at all.</p>
<h3>Comparing two secrets</h3>
<p>There is a small relative of this problem. The operator <code>==</code> on two texts stops at the first letter that differs. If you compare a secret code with it, the time says how many letters at the beginning were right. For this reason <code>verify_password</code> compares in <b>constant time</b>, which means that it always looks at all bytes. For passwords the crate does it for you. If you ever compare a secret by hand, a key in a header for example, do not use <code>==</code>. In our service the case does not come up, as you will see in the next lesson, because the tokens are looked up by their hash.</p>
<h3>The handler</h3>
[[handler]]
<p>Read it from top to bottom. The query asks for the row and accepts that there may be none. The line with <code>unzip</code> turns one optional pair into two optional values, the id and the stored text. Then <code>fits</code> is called in every case, with or without a stored text. Only after that does the code look at whether there is an id. Both conditions have to hold before a session is opened, and there is a single way to say no.</p>
<p>The order looks a bit clumsy, and a colleague may want to tidy it up one day by leaving early. That is what the comment is for. A comment that explains why the code is slower than necessary is among the most useful ones you can write.</p>
<h3>What the even way costs</h3>
<p>Now unknown names cost a full hash as well, so nonsense requests are as expensive as real ones. That is a gift to somebody who wants to overload the service. The semaphore from the last lesson limits the damage, and the limit on attempts in the last lesson of this chapter stops it earlier. Security measures often create the need for the next one. It is good to know the chain and not only the single link.</p>
<p>How far should you go? In an internal tool where all names are in the address book, the even way gains you nothing. For everything with members from outside it costs three lines, so write them. But do not try to make the whole service answer in constant time. The database, the network and the other visitors make the times vary anyway. What must not depend on the secret is the one large, visible difference.</p>
<p>Watch the log as well. A line such as "login failed for asha" is useful, and it is allowed to be precise, since visitors do not see it. But people sometimes type their password into the field for the name. If you log every unknown name, some of these lines contain passwords. Write down that the name was unknown, and leave out the text.</p>
<p>A common mistake in the other direction is a short random pause before each answer. The pause disappears in the average after enough attempts, and honest members wait for nothing.</p>
<p>When you review a login, ask two things. Can I tell from the text whether the name exists? And can I tell with a stopwatch?</p>
''', viz=viz('axvlogin'),
 timing=prog('timing', {'src/main.rs': TIMING}, notes={'src/main.rs': {'None => false,': 'The early exit. The clock tells on it.', 'let ok = fits(password, stored.unwrap_or(&self.dummy));': 'The hash is always calculated.', 'ok && stored.is_some()': 'The dummy can never let anybody in.'}}, title='The same refusal, measured'),
 handler=show('The login handler, from src/main.rs', SESSION_MAIN[SESSION_MAIN.index('async fn login('):SESSION_MAIN.index('async fn logout(')].strip(), {2: 'fetch_optional, because an unknown name is a normal case.', 4: 'Runs for unknown names too.', 7: 'One sentence for all failures.'})),
 kw=['401', 'user enumeration', 'timing attack', 'constant time', 'dummy hash', 'fetch_optional', 'forgotten password', 'registration'])

K.lesson('session', 'A cloakroom ticket for the browser', fill('''
<p>In the theatre you hand in your coat and get a ticket with a number. The ticket says nothing about you. It does not carry your name or the colour of the coat. It only fits to a hook, and the list of hooks is behind the counter. When you leave, the coat comes back and the hook is free. A photo of the ticket is worth nothing the next day.</p>
<p>A <b>session</b> works in the same way. After the login the server makes a random number, the <b>token</b>, gives it to the browser, and writes down in a table to whom it belongs. The comparison has a weak spot. A theatre ticket can be used by one person at a time. A token is a text, and a text can be copied without anybody missing it. Whoever has the copy is Asha for the server. That is why the rest of this lesson treats the token like a password.</p>
<h3>Why it has to be random</h3>
<p>Suppose the token were the id of the member, or a counter. Then somebody with the token 1041 would try 1040. We take 32 bytes from the random source of the operating system. That gives 2 to the power of 256 possibilities, a number with 78 digits. Nobody guesses it, not even with all computers of the world. A normal random generator for games is not good enough, since its next number can often be computed from the last ones. The crate <code>getrandom</code> asks the system directly.</p>
<p>In the table we store the SHA-256 of the token and not the token. If the table is stolen, the thief has only the hashes, and a hash sent as a cookie is hashed once more and fits nothing. You may wonder why a fast hash is allowed here. A password is short and comes from a human head, so it can be guessed, and each guess must be expensive. The token is long and random, so there is nothing to guess, and we need the hash with every request.</p>
[[file]]
<h3>The cookie and its four words</h3>
<p>A <b>cookie</b> is a small text that the server sends once and the browser returns with every request to the same address. The words behind it tell the browser how to treat it.</p>
<p><code>HttpOnly</code> hides the cookie from JavaScript. If somebody manages to run a script in our page, it cannot read the token and send it away. <code>Secure</code> means that the cookie travels only over an encrypted connection, so nobody in the same café network can read it. <code>SameSite=Lax</code> means that it is not sent along when another website makes a form that posts to us. And <code>Path=/</code> makes it valid for the whole site. The name begins with <code>__Host-</code>. With this beginning, browsers accept the cookie only if it is secure, has the path <code>/</code>, and names no other domain, so a neighbouring subdomain cannot plant one.</p>
[[viz]]
<p>Play the case with the logout. The row is deleted, and a copy of the cookie that is sent later finds nothing. This is the great strength of sessions: the server can end them at once. It also means that a logout must delete the row. If it only removes the cookie from the browser, every copy lives on.</p>
<h3>From the registration to the logout</h3>
[[session]]
<p>The first request tries the password <code>dune</code> and gets 422, because we want at least 12 characters. The wrong password and the unknown name get the same answer, letter by letter. After the right login the answer contains the cookie, and curl stores it in <code>jar.txt</code>, as a browser would. The request to <code>/me</code> with the cookie says asha.</p>
<p>Compare the cookie with the row in the table. The two texts have nothing in common, though they belong together. The row knows the member and the end, which is 14 days away.</p>
<h3>The request that Asha did not want</h3>
<p>Now look at the logout with the header <code>Origin: https://evil.example</code>. The server said 403, although the cookie was right. Here is the danger behind it. Asha is logged in and visits another website. That page contains a form that posts to our address, and a script sends it. The request comes from Asha's own browser. If the browser adds the cookie, our server believes that Asha has pressed a button. This is <b>cross-site request forgery</b>, short CSRF.</p>
<p>Modern browsers say where a request comes from, in the headers <code>Origin</code> and <code>Sec-Fetch-Site</code>, and a page cannot change them. The layer <code>CsrfLayer</code> of tower-http, new in version 0.7, looks at them. For everything except GET, HEAD and OPTIONS it refuses requests from foreign pages. A program such as curl sends neither header and is let through, since it has no foreign cookies to abuse. There are two conditions. GET must never change anything, and a proxy in front of the service must pass on <code>Host</code> and <code>Origin</code> unchanged.</p>
<p>With <code>SameSite=Lax</code> most of these requests already come without a cookie. Two nets are not too many here, because old browsers and subdomains slip through the first one.</p>
<h3>Price and care</h3>
<p>Each request now needs one more query. On a table with a primary key that is a fraction of a millisecond. If it ever becomes too much, keep the answer in memory for some seconds, and accept that a logout then takes some seconds too. Old rows should be deleted once a day, since the query ignores them but the table keeps growing. And there are moments when all sessions of a member have to go: when the password is changed, and when an account is locked. That is a single <code>DELETE</code>.</p>
<p>Our cookie has no <code>Max-Age</code>, so the browser may forget it when it is closed. The end that counts is in the table. A date in the cookie is only a wish, because the person at the other end can change it.</p>
<p>A widespread belief is that sessions are old-fashioned and tokens with a signature are the modern way. For a website with one service, a table with sessions is simpler and safer. The next lesson shows when the other way is worth its price.</p>
''', viz=viz('axvsess'),
 file=show('src/session.rs', SESSION.strip(), at(SESSION.strip(), {'getrandom::fill': 'Random bytes from the operating system.', 'Sha256::digest(token)': 'Fast is fine here, because nobody can guess 32 random bytes.', 'INSERT INTO sessions': 'Only the hash is stored.', '.http_only(true)': 'JavaScript cannot read it.', 'expires_at > now()': 'The end date is checked by the database.', 'DELETE FROM sessions': 'The row goes first. The cookie is only cleaned up.'})),
 session=serve('session', F(SESSION_MAIN, **SF), [
  {'m': 'POST', 'path': '/members', 'json': {'name': 'asha', 'password': 'dune'}},
  {'m': 'POST', 'path': '/members', 'json': A},
  {'path': '/me', 'note': 'No cookie yet.'},
  {'m': 'POST', 'path': '/login', 'json': dict(A, password='correct horse'), 'note': 'A wrong password, and then an unknown name.'},
  {'m': 'POST', 'path': '/login', 'json': {'name': 'zoe', 'password': 'correct horse'}},
  {'m': 'POST', 'path': '/login', 'json': A, 'jar': True, 'note': '-c stores cookies in a file, -b sends them.'},
  {'path': '/me', 'jar': True},
  {'sql': "SELECT member_id, left(encode(token_hash, 'hex'), 16) AS token_hash, expires_at::date - current_date AS days FROM sessions"},
  {'m': 'POST', 'path': '/logout', 'jar': True, 'h': {'Origin': 'https://evil.example', 'Sec-Fetch-Site': 'cross-site'}, 'note': 'What a browser sends when a foreign page posts the form.'},
  {'m': 'POST', 'path': '/logout', 'jar': True, 'h': {'Origin': 'http://localhost:3000', 'Sec-Fetch-Site': 'same-origin'}, 'note': 'Our own page.'},
  {'path': '/me', 'jar': True},
 ], pg=True, only=['src/main.rs'], notes={'src/main.rs': {'struct Login': 'No Debug on purpose. A password that cannot be printed does not land in a log.', 'chars().count())': 'The upper limit keeps somebody from sending a book as a password.', '.layer(CsrfLayer::new())': 'Refuses changing requests that come from foreign pages.', 'Passwords::new(2)': 'At most two hashes at the same time.'}}, title='Register, log in, log out')),
 kw=['session', 'cookie', 'token', 'HttpOnly', 'Secure', 'SameSite', '__Host-', 'CSRF', 'CsrfLayer', 'Origin', 'Sec-Fetch-Site', 'logout', 'getrandom'])

K.lesson('jwt', 'Signed tokens, and what they cannot do', fill('''
<p>There is another kind of ticket. The host of a festival gives each guest a paper on which everything is written: the name, the area, the date, and at the bottom a wax seal. The guard at the third gate has no list and no telephone. He looks at the seal and at the date and lets the guest in. That is wonderful when there are thirty gates. It is less wonderful when the host wants to throw somebody out in the afternoon. The paper stays good until the evening.</p>
<p>A <b>JWT</b>, a JSON Web Token, is such a paper. The seal is a <b>signature</b>, a code that only somebody with the secret key can compute. The comparison is good, including its drawback. Only one thing is different: the paper is not in an envelope. Everybody who holds it can read it.</p>
<h3>Three parts and two dots</h3>
<p>The text has three parts with dots between them. The <b>head</b> names the method of signing. The <b>body</b> holds the statements, called claims: <code>sub</code> says who it is about, <code>exp</code> when it ends, <code>aud</code> for which service it was made. The third part is the signature over the first two. Head and body are written in Base64, which is a way of writing with 64 harmless characters. It is no encryption.</p>
[[viz]]
<p>The program makes a token that is good for 15 minutes and then plays the member who wants more than he is allowed to.</p>
[[jwt]]
<p>The line after the three parts was read without any key. Never put anything into a body that the person must not see, and no password at all.</p>
<p>Then the attempts, one by one. The untouched token is accepted. In the second one the body was replaced, and it now says librarian. The signature was made for the old text, so it does not fit any more, and the answer is InvalidSignature. In the third the head says that the method is <code>none</code>, that is, without a signature. The crate does not even know such a method. In the fourth the head names another method than ours, and it is refused before anything is calculated.</p>
<p>Look at the two old tokens. One ended 5 seconds ago and is accepted, because we allow 10 seconds of difference. This allowance is called <b>leeway</b>. Two servers never have exactly the same time, and without it a fresh token can be refused by a server whose clock runs behind. The crate allows 60 seconds unless you choose. The token that ended 15 minutes ago is refused.</p>
<h3>Who decides about the method</h3>
<p>The most important line of the program is <code>Validation::new(Algorithm::HS256)</code>. The server names the method it accepts. This sounds obvious, and it was missing in many libraries.</p>
[[story]]
<p>The lesson goes beyond JWT. A message must not tell its receiver how it wants to be checked. The crate <code>jsonwebtoken</code> asks for the method in the types: you cannot call <code>decode</code> without a <code>Validation</code>. The functions that skip the check live in a module with the name <code>dangerous</code>, so a search through the code finds every use.</p>
<h3>The secret</h3>
<p>HS256 uses one secret for signing and for checking. If it is short, somebody with a single token can try out secrets at home until the signature fits, at the speed of a fast hash. So take 32 random bytes, for instance from <code>openssl rand -hex 32</code>, and give them to the program through the environment, never through the source code. If other services shall check the tokens but not make them, take a method with two keys such as EdDSA or ES256. Then only the login service holds the private key, and all others know the public one.</p>
<h3>What a signed token cannot do</h3>
<p>It cannot be taken back. Suppose Asha loses her laptop at ten and we lock her account at once. A token that was made at five to ten is good until ten past ten, whatever our database says. In the same way a librarian who changes jobs keeps the role until the token ends. You can keep a list of forbidden tokens and ask it with every request. But then you have the table of the last lesson again, together with all the complexity of the signature.</p>
<p>So a common arrangement uses both. The <b>access token</b> is signed and lives only 5 to 15 minutes. With it the services answer without a table. Beside it there is a <b>refresh token</b>, a random number with a row in a table, exactly like our session. When the first has run out, the client sends the second and gets a new pair. Each refresh token is good for one use. If an old one appears a second time, somebody has a copy, and all tokens of this login are deleted. At a logout the row disappears, and at most 15 minutes later the last access token is worthless too.</p>
[[table]]
<h3>When to take which</h3>
<p>For the library we keep the session. There is one service, it has a database anyway, and a logout works at once. A signed token pays off when many services must know who is calling and cannot all ask one table, or when somebody else runs the login and hands you tokens. In the second case you only check, with the public key of the other side, and the same four questions apply: method, signature, time, audience.</p>
<p>In the browser do not put a token into <code>localStorage</code>. Every script on the page can read it there. If it has to live in the browser, the cookie with <code>HttpOnly</code> is its place, whatever kind of token it is.</p>
<p>Keep the difference in one line. A session asks the table who you are, and a signed token brings the answer along and stays right only until something changes.</p>
''', viz=viz('axvjwt'),
 jwt=prog('jwt', {'src/main.rs': JWT}, notes={'src/main.rs': {'const SECRET': 'In a real service this comes from the environment.', 'Validation::new(Algorithm::HS256)': 'The method is fixed here. What the head says is only compared with it.', 'rules.set_audience': 'A token for another service is refused.', 'rules.set_required_spec_claims': 'A token without an end or without an audience is refused.', 'rules.leeway = 10;': 'Allowed difference between two clocks, in seconds.', 'fn b64(': 'Only needed to build the changed tokens for this test.', 'dangerous::insecure_decode': 'Reads without checking. The name is a warning.'}}, title='One good token and five attempts'),
 story=story('Libraries that believed the token', 'made public by April 2015, Tim McLean', '<p>Tim McLean looked at libraries for JWT and found two mistakes in many of them. Some accepted a token whose head said that the method was none, and so they checked no signature at all. Others let the token choose between two families of methods. An attacker could take the public key of a server, which everybody may know, and use it as the secret of the other method. The server then checked the forged token and found it good. His advice was that the server has to fix the method and must not read it from the token.</p>', 'https://auth0.com/blog/critical-vulnerabilities-in-json-web-token-libraries/'),
 table=table(['', 'Session in a table', 'Signed token'], [['Who knows the person', 'the row', 'the token itself'], ['Work per request', 'one short query', 'one signature, no network'], ['Logout', 'at once', 'when the token ends'], ['A changed role', 'counts with the next request', 'counts with the next token'], ['Good for', 'one service with a database', 'many services, or a foreign login']])),
 kw=['JWT', 'signature', 'claims', 'exp', 'aud', 'leeway', 'HS256', 'algorithm none', 'refresh token', 'access token', 'jsonwebtoken', 'Validation', 'localStorage'])

K.lesson('extractor', 'A handler that strangers cannot reach', fill('''
<p>Behind the public rooms of the library there is a door with the sign "staff". A sign is a request. The lock beside it is a rule. On a busy day somebody follows the sign to the wrong side, and only the lock keeps him out. Many services have a sign: the button is hidden for people who may not use it. The address behind the button is open to everybody who types it.</p>
<p>In this lesson the door gets a lock, and we build it so that nobody can forget it. The comparison ends at the third question of the chapter. A lock knows the group staff. It does not know that Ravi may open his own locker and not the one beside it. In most services this is where the real holes are.</p>
<h3>The check that is missing in one place</h3>
<p>With what we have, each handler could begin with three lines: read the cookie, look into the table, return 401 if there is nobody. With forty handlers these lines are copied forty times. In the forty-first somebody forgets them. The program compiles, all tests pass, since the tests were written by the same tired person, and the route is open to the world.</p>
<p>In the first chapter you wrote an extractor for paging. Now we write one for people. A type <code>Member</code> can be created only by looking up the session. A handler that has <code>Member</code> among its arguments cannot be reached without one, since Axum has no value to call it with. The check became part of the type.</p>
[[member]]
<p>The second type, <code>Librarian</code>, uses the first and asks one more question. The field inside is private. No other file can make a <code>Librarian</code> by hand, so the only way to get one is through the check. The answers differ: without a session it is 401, please log in. With a session and the wrong role it is 403, we know you, and the answer is no.</p>
[[viz]]
<h3>Is it yours</h3>
<p>Asha looks at her loan under <code>/loans/1</code>. Ravi is logged in too, and he changes the number in the address. He is a real member with a real session, and the route is meant for members. If the handler simply loads loan 1, he reads what Asha has borrowed. No password was broken and no tool was needed. This mistake is so common that lists of the most frequent security holes put it in the first place. It is called <b>broken access control</b>, or IDOR, for insecure direct object reference.</p>
<p>The role does not help here. The question depends on the row, so it belongs into the query. Look at the condition in <code>loans::one</code>: the id must fit, and the loan must belong to this member, or the person works here.</p>
[[roles]]
<p>Go through the run with the eyes of each person. Nobody is logged in, so adding a book gives 401. Asha is a member, so the same request gives 403. Meera is a librarian and gets 201, and the log says who did it. Asha then borrows the book. Her request has no body at all. The name comes from the session, and there is no field in which she could write another one.</p>
<p>Now the two requests of Ravi. For loan 1, which exists and is not his, he gets 404. For loan 99, which does not exist, he gets the same 404 with the same text. If we answered 403 for the first, he would learn that this loan exists, and by counting he could find out how many there are. Meera sees loan 1, because the last part of the condition is true for her.</p>
<h3>Why not a layer</h3>
<p>A layer could also check the session, for a whole group of routes at once. That is a good second net for an area such as <code>/admin</code>, because a new route in this group is protected from the first minute. But a layer has two gaps. A route added after it is not covered, as you saw with the panics in the first chapter. And the handler gets no value, so it has to ask again who is there. The extractor gives the check and the person in one step. Take the extractor as the rule and the layer in addition where a whole area is closed.</p>
<h3>What happens per request</h3>
<p>When the request for a loan comes in, <code>from_request_parts</code> reads the cookie, hashes the token, and asks for the session and then for the member. That is two short queries before the handler starts. They could be one with a join, and that is a good exercise. The role is read fresh every time. If Meera leaves the library and her role is changed, her next click is already refused. With a signed token this would take until its end.</p>
<h3>Roles without a jungle</h3>
<p>Two roles are easy. In larger systems the number grows, and code such as <code>role == "librarian" || role == "manager" || role == "admin"</code> spreads through all files. Put a stop to it early. Write one function with the name of the permission, for example <code>may_add_books</code>, and let only this function know the roles. When the rules become truly complicated, there are separate languages for policies. With fewer than ten rules you do not need one.</p>
<p>The new types are also good for the reader. The signature of <code>add_book</code> says in its first argument who may call it. In a review you go through the list of routes and look at one word per handler. If a handler has neither <code>Member</code> nor <code>Librarian</code>, it is public, and somebody should be able to say why.</p>
<p>One belief remains to be corrected. Long random ids in the address, called UUIDs, do not replace the check. They make guessing hard. But an address is copied into mails, chats and logs, and whoever has it can open it. The condition on the owner costs one line and keeps working after the address has travelled.</p>
<p>So let the type answer who somebody is, let the role answer what he may do, and let the query answer what belongs to him.</p>
''', viz=viz('axvguard'),
 member=show('src/member.rs', MEMBER.strip(), at(MEMBER.strip(), {'#[derive(Debug, Clone)]': 'Can be printed, because no secret is in it.', 'CookieJar::from_headers': 'Reads the cookie from the head of the request.', 'ok_or(AppError::NotLoggedIn)': 'Nobody there: 401, and the handler never runs.', 'pub struct Librarian(Member)': 'The field is private, so other files cannot build a Librarian.', 'Err(AppError::NotAllowed)': 'Known, but not allowed: 403.'})),
 roles=serve('roles', FULL, [
  {'m': 'POST', 'path': '/members', 'json': A}, {'m': 'POST', 'path': '/members', 'json': R}, {'m': 'POST', 'path': '/members', 'json': ME},
  {'sql': "UPDATE members SET role = 'librarian' WHERE name = 'meera'", 'note': 'The first librarian is made by hand. No form offers this.'},
  {'m': 'POST', 'path': '/books', 'json': {'title': 'Dune', 'copies': 2}, 'note': 'Nobody is logged in.'},
  dict(login(A), note='Asha logs in.'),
  {'m': 'POST', 'path': '/books', 'json': {'title': 'Dune', 'copies': 2}, 'jar': True},
  dict(login(ME), note='Meera, the librarian.'),
  {'m': 'POST', 'path': '/books', 'json': {'title': 'Dune', 'copies': 2}, 'jar': True},
  dict(login(A), note='Asha again.'),
  {'m': 'POST', 'path': '/books/1/loans', 'jar': True},
  {'path': '/loans/1', 'jar': True},
  dict(login(R), note='Now Ravi. He changes the number in the address.'),
  {'path': '/loans/1', 'jar': True},
  {'path': '/loans/99', 'jar': True},
  dict(login(ME), note='And Meera once more.'),
  {'path': '/loans/1', 'jar': True},
 ], pg=True, only=['src/loans.rs'], sub=[(r'(__Host-session=\w{8})\w+', r'\1...')], notes={'src/loans.rs': {'who: Librarian': 'The first argument says who may come in.', 'book, me.name': 'The borrower is the person of the session.', 'AND (l.member = $2 OR $3)"': 'The owner, or somebody who works here. Otherwise there is no row.'}}, title='Four people, one service')),
 kw=['extractor', 'FromRequestParts', 'Member', 'Librarian', '401', '403', '404', 'role', 'IDOR', 'broken access control', 'owner check', 'UUID', 'middleware'])

K.lesson('limit', 'Slow down whoever keeps guessing', fill('''
<p>A lock with four digits has ten thousand positions. A patient person with a free afternoon opens it. The cash machine has the same four digits and is safe, because it keeps the card after three wrong attempts. The lock got no better. The number of attempts got small.</p>
<p>Our login is a lock with no such limit. The slow hash protects the stolen table. It does little against somebody who stands at the front door and tries the fifty most common passwords for each member. There is even a lazier way. Lists of names and passwords from other websites are traded, and since people use the same password in many places, a thief simply tries each pair once. This is called <b>credential stuffing</b>. The cash machine is a good model with one exception. It can keep the card. If we lock an account after three mistakes, a joker can lock out every member of the library before breakfast.</p>
<h3>Count, and make them wait</h3>
<p>A <b>rate limit</b> says how many times something may be done in a certain time. For the login we allow 5 attempts per name in a minute. Then the answer is 429, too many requests, with the header <code>Retry-After</code> that says how many seconds to wait. After a login that works, the count starts anew.</p>
<p>Do the calculation once. With 5 attempts per minute somebody can make 7,200 in a day against one name. That is enough to find <code>123456</code> and hopeless against a password of 12 characters that is on no list. Without a limit our service would check about 130 per second, more than 11 million a day.</p>
[[file]]
<p>The heart is a map from the name to a counter and the time of the first attempt. <code>take</code> is called before the hash. This order matters, because the hash is the expensive part, and the limit shall protect it too. The attempt is counted before the result is known. If it were counted only after the failure, a hundred requests that arrive together would all pass the check first, and that is the race of the last chapter again.</p>
<p>The line with <code>retain</code> throws away old entries. Without it the map would grow with each invented name until the memory is full. A protection must not become a new weak spot.</p>
[[limit]]
<p>Eight guesses arrive together. Five are checked and get 401, three get 429 at once, without any hash. That is why the first answer came after nearly no time. Then Asha herself comes with the right password, and she gets 429 as well. She has to wait for a minute. This is the weak side of counting by name, and nobody should hide it: a stranger can annoy a member.</p>
<h3>By name, by address, or both</h3>
<p>If you count by the network address, the joker locks out only himself. But a school with 800 pupils may have one single address, and an attacker rents ten thousand. So most services use several limits side by side. A narrow one for the pair of name and address, a wider one for the name alone, and a wide one for the address. After many failures a second factor or a mail to the owner is better than a closed door.</p>
<p>The address has a trap of its own. Behind a proxy or a load balancer all requests seem to come from the proxy. The real address then stands in a header such as <code>X-Forwarded-For</code>, and every client can write this header himself. Trust it only if your own proxy sets it, and read the entry that your proxy has added, not the first in the list.</p>
<h3>Where the count lives</h3>
<p>Our map is in the memory of one process. With three copies of the service an attacker gets three times as many attempts, and a restart sets everything back to zero. For a small service this is good enough and has no moving parts. When it is not, the counter moves to a shared place, usually Redis with its <code>INCR</code> and an end time. The course on System Design treats the different ways of counting in the chapter on rate limiting. You can use what is here without it.</p>
<p>A limit in front of the login does not replace a limit in front of everything. Proxies such as nginx and the services of the cloud providers can count by address before a request reaches your program. Take both, since the proxy does not know the names in your forms.</p>
<h3>Secrets of the service itself</h3>
<p>The members have secrets, and the program has some too: the password of the database, the key for signed tokens, the key for the mail service. Three rules cover most accidents. They come from outside, through the environment or a file that the server provides, and never from the source code. A key in a git repository stays in its history even after it was deleted, so if it happens, make a new key and do not only remove the line. And they are not printed. For this, wrap them in a type of your own whose <code>Debug</code> writes three stars. The last chapter of this part does exactly that.</p>
<h3>Before you open the doors</h3>
<p>Go through this list with a colleague. All traffic is encrypted. Passwords are hashed with Argon2id. The login says one sentence. Tokens are random, are stored as hashes, and end. Each handler with data of a person has the person in its arguments, and each query for a row has the owner in its condition. Attempts are limited. The log contains names and events and no secrets, and somebody reads it. When failed logins jump from ten to ten thousand an hour, you want to know it on the same day.</p>
<p>Security is not a state that you reach. Libraries get repairs, and you have to install them. The command <code>cargo audit</code>, a small tool you can install, compares your <code>Cargo.lock</code> with a public list of known problems. Let it run in your automatic tests, and update the crates of the login first when it speaks up.</p>
<p>To close with the cash machine: a short secret can be good enough when the number of attempts is small, and no secret is good enough when it is not.</p>
''',
 file=show('src/limit.rs', LIMIT.strip(), at(LIMIT.strip(), {'pub struct Limiter(': 'One map for all clones of the state. A std Mutex is right, since nothing is awaited while it is locked.', 'map.retain(': 'Forgets everybody whose minute is over.', 'map.entry(name.to_lowercase())': 'The name in small letters, so that Asha and asha share one count.', 'seconds: left.as_secs() + 1': 'Rounded up, so that the client does not come back too early.', '*tries += 1;': 'Counted before the result is known.'})),
 limit=serve('limit', FULL, [
  {'m': 'POST', 'path': '/members', 'json': A},
  {'burst': 8, 'm': 'POST', 'path': '/login', 'json': dict(A, password='guess number one'), 'time': True, 'note': 'Eight guesses at the same moment.'},
  {'m': 'POST', 'path': '/login', 'json': A, 'note': 'Now the right password, from Asha herself.'},
 ], pg=True, only=[], title='Five attempts per minute')),
 kw=['rate limit', '429', 'Retry-After', 'brute force', 'credential stuffing', 'X-Forwarded-For', 'secrets', 'environment', 'cargo audit', 'account lockout'])

K.lesson('levels', 'Practice: lock your own library', fill('''
<p>First the ladder, then a lab in which you try to break your own service. Attack only programs that are yours. The Assignments tab holds three smaller tasks with tests.</p>
[[ladder]]
[[grow]]
[[lab]]
<h3>Two larger assignments</h3>
<p><b>Medium.</b> Write <code>POST /me/password</code>. It asks for the old and the new password, checks the old one, stores the new hash, and deletes all sessions of this member except the current one. Do the update and the delete in one transaction. Test it with two cookie files, one for the laptop and one for the phone.</p>
<p><b>Hard.</b> Add refresh tokens. <code>POST /token</code> with a session returns a JWT for 10 minutes and a random refresh token. <code>POST /token/refresh</code> gives a new pair and makes the old refresh token invalid. If an old one is used a second time, delete all refresh tokens of this login. A hint: keep a column with an id for the whole family of tokens, and use one <code>DELETE ... RETURNING</code>, so that two requests with the same token cannot both succeed.</p>
''', ladder=ladder('<p>Two questions: who are you, and may you do this. A password is stored as a slow hash, a login gives a random token.</p>',
        '<p>Argon2id in <code>spawn_blocking</code>, one sentence for all failures, a session in a table, a cookie with HttpOnly, Secure and SameSite.</p>',
        '<p><code>Member</code> and <code>Librarian</code> as extractors, the owner inside the query, CSRF protection, a limit on attempts, equal time for unknown names.</p>',
        '<p>Signed tokens with a fixed method and refresh tokens, keys that can be changed, second factors, passkeys, and an eye on failed logins.</p>'),
 grow=grow('Hash and session.', 'Extractors, roles, owners.', 'Limits, tokens for many services, monitoring.'),
 lab=lab('a library with members', '<ol><li>Download the project of the lesson with the four people, and run it on an empty database.</li><li>Register two members and make one of them a librarian with <code>psql</code>.</li><li>Log in with <code>-c asha.txt</code> and <code>-c ravi.txt</code>, so that you have two cookie files. Try to read the loan of the other.</li><li>Remove the condition on the owner from the query, and try again. Put it back.</li><li>Copy the cookie, log out, and send the copy. You must get 401.</li><li>Look into the tables <code>members</code> and <code>sessions</code>. Could you log in with what you see there?</li><li>Measure the login of a known and an unknown name with <code>curl -w "%{time_total}"</code>, ten times each.</li></ol>')),
 kw=['beginner', 'expert', 'lab', 'assignments', 'refresh token rotation'])

K.lesson('recap', 'Chapter summary', fill('''
<p>The library knows its members now. It keeps their passwords without knowing them, gives them a ticket that it can take back, and asks for each request who is there and what belongs to this person. All of that was checked by hand, with curl. After the next change we would have to do it all again. That is what tests are for.</p>
[[recap]]
[[files]]
''', recap=recap([
    '<b>Passwords</b>: Argon2id with its own salt, in <code>spawn_blocking</code>, behind a semaphore. SHA-256 is too fast for them.',
    '<b>Login</b>: one sentence and the same work for unknown names. Status 401.',
    '<b>Session</b>: 32 random bytes in a cookie with HttpOnly, Secure, SameSite. The table has only the hash. Logout deletes the row.',
    '<b>JWT</b>: readable by all, signed, cannot be taken back. The server fixes the method and checks end and audience.',
    '<b>Extractors</b> <code>Member</code> and <code>Librarian</code> make the check part of the type. The owner belongs into the query, and a foreign row is a 404.',
    '<b>Limits</b>: count attempts before the hash, answer 429 with <code>Retry-After</code>.'],
    'Tests for the whole service: without a network, with a real database, and with time that you control.'),
 files=files('Three tasks without crates: decide between 401, 403 and 404, check the claims of a token, and count attempts in a window.')),
 kw=['summary', 'recap'])

K.quiz('e', 'What does the server store for a password?', ['The result of a slow hash with a salt', 'The password, encrypted with a key', 'The password itself', 'Only the length of the password'], 0, 'No way back.', 'What is encrypted can be decrypted by whoever has the key, and the key lies on the same server. A hash can only be compared.')
K.quiz('e', 'Asha is logged in and asks for something that only librarians may do. Which status fits?', ['403', '401', '404', '500'], 0, 'We know who she is.', '401 means that the server does not know who is asking and wants a login. Asha has logged in, and a second login would not change the answer.')
K.quiz('e', 'What is a salt?', ['A random text, different for each member, that is mixed into the password', 'A secret key that all passwords share', 'A second password', 'The number of rounds of the hash'], 0, 'Two equal passwords in the table.', 'It is stored openly beside the hash. Its work is to make equal passwords look different and prepared lists useless.')
K.quiz('e', 'What must a logout do in our service?', ['Delete the row of the session in the database', 'Change the password', 'Only remove the cookie from the browser', 'Restart the service'], 0, 'What about a copy of the cookie?', 'Removing the cookie is polite but does not stop a copy. Only the row decides whether a token is good.')
K.quiz('m', 'Why is SHA-256 fine for the token of a session but not for a password?', ['The token is long and random, so there is nothing to guess', 'SHA-256 is slower for long texts', 'Tokens are not secret', 'The cookie is encrypted'], 0, 'What does the thief try?', 'A slow hash makes guessing expensive. Nobody can guess 32 random bytes, so a fast hash is enough and saves time with each request.')
K.quiz('m', 'The login answers in 1 ms for unknown names and in 16 ms for known ones. What is the problem?', ['Strangers can find out who is a member', 'The database lacks an index', 'Known members wait too long', 'The hash is too weak'], 0, 'The child at the door.', 'The words are the same and the time is not. Check the password against a dummy hash when the name is unknown.')
K.quiz('m', 'A member changes the role in the body of a JWT. What happens?', ['The signature no longer fits, and the token is refused', 'The change counts, since the body is readable', 'The token ends at once', 'The server repairs the token'], 0, 'The seal under the text.', 'Everybody can read and change the text, but only the holder of the secret can make a signature that fits to it.')
K.quiz('m', 'What does HttpOnly do?', ['JavaScript in the page cannot read the cookie', 'The cookie is sent only without encryption', 'The cookie works only for GET', 'The cookie is deleted when the browser closes'], 0, 'Who could read it otherwise?', 'It says nothing about encryption, that is the job of Secure. It keeps a script that somebody smuggled into the page away from the token.')
K.quiz('h', 'Ravi asks for loan 1, which belongs to Asha. Why does the service answer 404 and not 403?', ['So that he does not learn that this loan exists', 'Because he is not logged in', 'Because 403 is only for librarians', 'Because the loan was deleted'], 0, 'What does each answer tell him?', 'With 403 for foreign loans and 404 for missing ones, he could count all loans of the library. The same answer for both tells him nothing.')
K.quiz('h', 'An account must be locked at once. Tokens are JWTs that are good for 15 minutes. What is true?', ['The tokens stay good until they end, unless the service asks a table', 'All tokens become invalid when the row in the database changes', 'The signature changes with the account', 'The browser deletes the token'], 0, 'The guard has no telephone.', 'Checking a signature needs no database, and that is also the drawback. Short lives and a refresh token in a table keep the gap small.')
K.quiz('h', 'Why does the semaphore permit move into the closure of spawn_blocking?', ['So that it is given back when the calculation ends, not when the client leaves', 'Because closures run faster with it', 'So that the hash has more memory', 'Because Tokio demands it'], 0, 'The client hangs up in the middle.', 'A blocking calculation cannot be stopped. If the permit were freed with the request, more hashes than allowed would run at the same time.')
K.quiz('x', 'Interview: a colleague hides the delete button for normal members and says that the route is safe. What do you answer?', ['The route needs its own check, because anybody can send the request without the button', 'Good enough, if the address is not published', 'Good enough, if the ids are random', 'The button should be checked by JavaScript as well'], 0, 'A sign or a lock?', 'Everything in the browser belongs to the visitor. The check has to be in the handler, and for data of a person also in the query.')
spread(K)

K.calc('e', 'One hash takes 20 ms and 2 may run at the same time. How many logins per second are possible at most?', '100', 'One place first.', ['One second has 1000 ms.', 'One place manages 1000 / 20 = 50.', eq('50 × 2 = 100')], check=100)
K.calc('e', 'A login allows 5 attempts per minute for each name. How many are possible in one hour?', '300', 'An hour has 60 minutes.', ['5 attempts in each minute.', '60 minutes in an hour.', eq('5 × 60 = 300')], check=300)
K.calc('m', 'One Argon2id hash needs 19 MiB. 64 run at the same time. How many MiB do they need together?', '1216', 'Multiply in two steps.', ['60 × 19 = 1140.', '4 × 19 = 76.', eq('1140 + 76 = 1216')], check=1216)
K.calc('m', 'A token was made at minute 0 and is good for 15 minutes. The leeway is 1 minute. What is the last full minute in which it is accepted?', '16', 'Add the allowance.', ['It ends at minute 15.', 'The server allows 1 minute more.', eq('15 + 1 = 16')], check=16)
K.calc('h', 'A password has 4 characters, each one of 10 digits. One guess takes 15 ms. After how many seconds have all been tried by one core?', '150', 'How many codes are there?', ['10 × 10 × 10 × 10 = 10000 codes.', '10000 × 15 = 150000 ms.', eq('150000 / 1000 = 150')], check=150)
K.calc('h', '3 copies of the service each count on their own and allow 5 attempts per minute. An attacker uses all of them for 10 minutes. How many attempts does he get?', '150', 'Each copy knows only itself.', ['3 × 5 = 15 attempts per minute.', '10 minutes.', eq('15 × 10 = 150')], check=150)

K.assign('gate', 'e', 'Which answer',
         '<p>Write <code>answer(logged_in: bool, role: &amp;str, needs: &amp;str, exists: bool, owner: bool) -&gt; u16</code>. Nobody logged in gives 401. If <code>needs</code> is not empty and differs from the role, it is 403. A row that does not exist gives 404. A row of somebody else also gives 404, except for the role <code>librarian</code>. Otherwise 200. Check in this order.</p>',
         '''
fn answer(logged_in: bool, role: &str, needs: &str, exists: bool, owner: bool) -> u16 {
    todo!()
}
''', [('answer(false, "", "", true, false)', '401'), ('answer(true, "member", "librarian", true, true)', '403'), ('answer(true, "member", "", true, false)', '404'),
      ('answer(true, "librarian", "", true, false)', '200'), ('answer(true, "member", "", false, false)', '404'), ('answer(true, "member", "", true, true)', '200')],
         '''
fn answer(logged_in: bool, role: &str, needs: &str, exists: bool, owner: bool) -> u16 {
    if !logged_in {
        401
    } else if !needs.is_empty() && needs != role {
        403
    } else if !exists || !(owner || role == "librarian") {
        404
    } else {
        200
    }
}
''', 'Three questions in a fixed order, each with its own number.', '<p>The two cases of 404 look the same from outside. That is intended.</p>')
K.assign('claims', 'm', 'Check the claims',
         '<p>The signature is already checked. Write <code>claims_ok(now: u64, exp: Option&lt;u64&gt;, aud: Option&lt;&amp;str&gt;, want: &amp;str, leeway: u64) -&gt; Result&lt;(), &amp;\'static str&gt;</code>. A missing exp gives <code>Err("no exp")</code>. If now is larger than exp plus leeway it is <code>Err("expired")</code>. An audience that is missing or different gives <code>Err("audience")</code>. Huge numbers must not overflow.</p>',
         '''
fn claims_ok(now: u64, exp: Option<u64>, aud: Option<&str>, want: &str, leeway: u64) -> Result<(), &'static str> {
    todo!()
}
''', [('claims_ok(100, Some(200), Some("library"), "library", 10)', 'Ok(())'), ('claims_ok(205, Some(200), Some("library"), "library", 10)', 'Ok(())'),
      ('claims_ok(211, Some(200), Some("library"), "library", 10)', 'Err("expired")'), ('claims_ok(100, None, Some("library"), "library", 10)', 'Err("no exp")'),
      ('claims_ok(100, Some(200), None, "library", 10)', 'Err("audience")'), ('claims_ok(100, Some(u64::MAX), Some("cafe"), "library", 10)', 'Err("audience")')],
         '''
fn claims_ok(now: u64, exp: Option<u64>, aud: Option<&str>, want: &str, leeway: u64) -> Result<(), &'static str> {
    let exp = exp.ok_or("no exp")?;
    if now > exp.saturating_add(leeway) {
        return Err("expired");
    }
    if aud != Some(want) {
        return Err("audience");
    }
    Ok(())
}
''', 'ok_or with a question mark, then saturating_add.', '<p>The number in exp comes from outside, so a plain addition could panic. An attacker would be glad to find that.</p>')
K.assign('window', 'h', 'Count attempts in a window',
         '<p>Write <code>allowed(times: &amp;[u64], limit: usize, window: u64) -&gt; Vec&lt;bool&gt;</code>. The times are the seconds of the attempts of one name, in rising order. An attempt is allowed if fewer than <code>limit</code> allowed attempts happened in the last <code>window</code> seconds. An attempt that is exactly <code>window</code> seconds old does not count any more. Refused attempts are not counted.</p>',
         '''
fn allowed(times: &[u64], limit: usize, window: u64) -> Vec<bool> {
    todo!()
}
''', [('allowed(&[0, 1, 2, 3], 3, 60)', '[true, true, true, false]'), ('allowed(&[0, 1, 2, 59, 60], 3, 60)', '[true, true, true, false, true]'),
      ('allowed(&[], 3, 60)', '[]'), ('allowed(&[5, 5, 5], 1, 10)', '[true, false, false]'), ('allowed(&[0, 10, 20], 1, 10)', '[true, true, true]')],
         '''
use std::collections::VecDeque;

fn allowed(times: &[u64], limit: usize, window: u64) -> Vec<bool> {
    let mut recent: VecDeque<u64> = VecDeque::new();
    let mut out = Vec::new();
    for &t in times {
        while recent.front().is_some_and(|&first| t - first >= window) {
            recent.pop_front();
        }
        let ok = recent.len() < limit;
        if ok {
            recent.push_back(t);
        }
        out.push(ok);
    }
    out
}
''', 'Keep the allowed times in a queue and throw the old ones out at the front.', '<p>This sliding window is stricter than the counter of the lesson. There somebody could use 5 attempts at the end of one minute and 5 at the start of the next.</p>')

K.must('Passwords', 'Argon2id through the argon2 crate, spawn_blocking and a semaphore. One PHC text holds settings, salt and hash.')
K.must('Login', 'One sentence, status 401, and a dummy hash for unknown names. No Debug on the login struct.')
K.must('Session', '32 bytes from getrandom, SHA-256 in the table, cookie __Host- with HttpOnly, Secure, SameSite. Logout deletes the row. CsrfLayer.')
K.must('JWT', 'Validation::new with one fixed algorithm, exp and aud required, small leeway. Readable by all and not to be taken back.')
K.must('Permission', 'Member and Librarian as extractors: 401 and 403. The owner in the WHERE of the query: 404.')
K.must('Limits', 'Count before the hash. 429 with Retry-After. By name and by address. Shared counters when there are several copies.')

T = K.topic(
    slug='rs-axum-auth', topic='rs-axum-auth', step=(1, 'Build the service', 'rs-ax1', 'One library service: requests, a real database and logins.', 'Advanced'),
    title='Logins in Axum: passwords, sessions, tokens and permissions', short='Auth in Axum', badge='A.3', minutes=100,
    lead='The library learns who is asking. Store passwords so that a thief gains nothing, log members in with a session that can be taken back, understand signed tokens, let the types of your handlers keep strangers out, and slow down whoever keeps guessing.',
    desc='Axum authentication and authorization: argon2 0.6 Argon2id, salt, PHC string, spawn_blocking, Semaphore, timing attack, dummy hash, session cookie, HttpOnly Secure SameSite __Host-, sha2, getrandom, CSRF CsrfLayer tower-http 0.7, JWT jsonwebtoken 12, algorithm none, leeway, refresh token, FromRequestParts Member extractor, roles, 401 403 404, IDOR, rate limit 429 Retry-After, secrets, cargo audit',
    summary='Argon2id, sessions, signed tokens, extractors for members and roles, and a limit on guesses.',
    keywords=['authentication', 'Argon2', 'session', 'JWT', 'CSRF', 'roles', 'rate limit'],
    recap='<p>Slow hashes for passwords, random tokens that can be taken back, types that keep strangers out, and queries that know the owner.</p>',
    added='2026-12-26')
