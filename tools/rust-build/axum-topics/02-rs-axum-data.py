# Axum in production A.2: sqlx 0.9.1 with PostgreSQL 16. Checked against the sqlx 0.9.1 source and CHANGELOG: the query
# macros and the .sqlx folder, sqlx::migrate!, PgPoolOptions defaults (10 connections, 30 s to wait, 10 min idle, 30 min
# life, test_before_acquire), rollback when a Transaction is dropped, SqlSafeStr (0.9.0, #3723), and sqlx-cli 0.9.1.
# PostgreSQL docs: READ COMMITTED, FOR UPDATE, max_connections. Story: GitLab, 31 January 2017.
# Every program is a real Cargo project (axumkit.py), compiled against and run with a real database at build time.
from cvkit import ladder, table, viz, eq
from coreaikit import recap
from pykit import grow
from rskit import RKit, chapter, files, show, lab, see, ossteps
from axumkit import prog, serve, story, fill, spread

chapter('rs-axum-data')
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
MIG = {'migrations/20261201090000_books.sql': M1, 'migrations/20261202090000_loans.sql': M2}

INJECT = '''
use sqlx::{AssertSqlSafe, PgPool};

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let db = PgPool::connect(&std::env::var("DATABASE_URL").unwrap()).await?;
    sqlx::query("INSERT INTO books (title, copies) VALUES ('Dune', 1), ('Emma', 2), ('Dubliners', 1)").execute(&db).await?;

    for title in ["Dune", "Finnegan's Wake", "x' OR 'a' = 'a"] {
        println!("title = {title}");
        let glued = format!("SELECT count(*) FROM books WHERE title = '{title}'");
        let n: Result<i64, _> = sqlx::query_scalar(AssertSqlSafe(glued)).fetch_one(&db).await;
        println!("  glued into the text: {}", n.map_or_else(|e| e.to_string(), |n| format!("{n} rows")));
        let n: i64 = sqlx::query_scalar("SELECT count(*) FROM books WHERE title = $1").bind(title).fetch_one(&db).await?;
        println!("  sent as a value:     {n} rows");
    }
    Ok(())
}
'''

GLUE = '''
use sqlx::PgPool;

async fn count(db: &PgPool, title: &str) -> Result<i64, sqlx::Error> {
    let sql = format!("SELECT count(*) FROM books WHERE title = '{title}'");
    sqlx::query_scalar(sql.as_str()).fetch_one(db).await
}

#[tokio::main]
async fn main() {
    let db = PgPool::connect(&std::env::var("DATABASE_URL").unwrap()).await.unwrap();
    println!("{:?}", count(&db, "Dune").await);
}
'''

POOL = '''
use std::time::{Duration, Instant};

use sqlx::postgres::PgPoolOptions;

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let db = PgPoolOptions::new()
        .max_connections(3)
        .acquire_timeout(Duration::from_millis(500))
        .connect(&std::env::var("DATABASE_URL").unwrap())
        .await?;

    let start = Instant::now();
    let tasks: Vec<_> = (1..=6)
        .map(|_| {
            let db = db.clone(); // the same pool, one more handle
            tokio::spawn(async move { sqlx::query("SELECT pg_sleep(0.2)").execute(&db).await })
        })
        .collect();
    for t in tasks {
        t.await.unwrap()?;
    }
    let took = start.elapsed().as_millis() / 100 * 100;
    tokio::time::sleep(Duration::from_millis(50)).await; // they are on their way back to the pool
    println!("6 queries of 200 ms on 3 connections: about {took} ms");
    println!("open connections: {}, idle: {}", db.size(), db.num_idle());

    // three handlers borrow a connection and forget to give it back
    let kept = [db.acquire().await?, db.acquire().await?, db.acquire().await?];
    let start = Instant::now();
    let err = sqlx::query("SELECT 1").execute(&db).await.unwrap_err();
    println!("with all 3 taken, after {} ms: {err}", start.elapsed().as_millis() / 100 * 100);
    drop(kept);
    println!("after they are dropped: {:?}", sqlx::query("SELECT 1").execute(&db).await.map(|_| "works again"));
    Ok(())
}
'''

TYPO = '''
use sqlx::PgPool;

pub async fn titles(db: &PgPool) -> Result<Vec<String>, sqlx::Error> {
    sqlx::query_scalar!("SELECT titel FROM books ORDER BY id").fetch_all(db).await
}

pub async fn add(db: &PgPool) -> Result<(), sqlx::Error> {
    sqlx::query!("INSERT INTO books (title, copies) VALUES ($1, $2)", "Dune", "three").execute(db).await?;
    Ok(())
}

fn main() {}
'''

CHECKED = '''
use sqlx::PgPool;

#[derive(Debug)]
struct Book {
    id: i64,
    title: String,
    copies: i32,
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;

    // query_as! fills a struct of ours
    let dune = sqlx::query_as!(
        Book,
        "INSERT INTO books (title, copies) VALUES ($1, $2) RETURNING id, title, copies",
        "Dune",
        2
    )
    .fetch_one(&db)
    .await?;
    println!("{dune:?}");

    // query! invents a struct with one field for each column
    let sums = sqlx::query!(
        r#"SELECT count(*) AS "books!", sum(copies) AS copies, max(copies) AS most FROM books WHERE copies > $1"#,
        10
    )
    .fetch_one(&db)
    .await?;
    println!("books {:?}, sum {:?}, most {:?}", sums.books, sums.copies, sums.most);

    // fetch_optional: no row is a normal answer
    let missing = sqlx::query_as!(Book, "SELECT id, title, copies FROM books WHERE id = $1", 99)
        .fetch_optional(&db)
        .await?;
    println!("book 99: {}", missing.map_or("not there".into(), |b| format!("{} {} {}", b.id, b.title, b.copies)));

    // query_scalar! for a single value
    let copies: i32 = sqlx::query_scalar!("SELECT copies FROM books WHERE title = $1", "Dune").fetch_one(&db).await?;
    println!("copies of Dune: {copies}");
    Ok(())
}
'''

OFFLINE = '''
use sqlx::PgPool;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;
    let n = sqlx::query_scalar!(r#"SELECT count(*) AS "n!" FROM books WHERE copies > $1"#, 0).fetch_one(&db).await?;
    println!("{n} titles on the shelf");
    Ok(())
}
'''

EXPAND = '''
use sqlx::PgPool;

/// What the old release does. It knows nothing about the new column.
async fn old_insert(db: &PgPool, title: &str) -> String {
    match sqlx::query("INSERT INTO books (title, copies) VALUES ($1, 1)").bind(title).execute(db).await {
        Ok(_) => "works".into(),
        Err(e) => format!("fails, {}", e.into_database_error().map_or("?".into(), |d| d.message().to_string())),
    }
}

async fn step(db: &PgPool, name: &str, sql: &'static str) {
    match sqlx::raw_sql(sql).execute(db).await {
        Ok(_) => println!("{name}: done"),
        Err(e) => println!("{name}: refused, {}", e.into_database_error().map_or("?".into(), |d| d.message().to_string())),
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;
    println!("old release, before: {}", old_insert(&db, "Dune").await);

    step(&db, "all at once", "ALTER TABLE books ADD COLUMN language text NOT NULL").await;

    step(&db, "1 expand  ", "ALTER TABLE books ADD COLUMN language text").await;
    println!("  old release: {}", old_insert(&db, "Emma").await);
    step(&db, "2 fill    ", "UPDATE books SET language = 'en' WHERE language IS NULL").await;
    println!("  old release: {}", old_insert(&db, "Ulysses").await);
    step(&db, "3 contract", "ALTER TABLE books ALTER COLUMN language SET NOT NULL").await;

    println!("(now the old release is switched off)");
    step(&db, "2 fill    ", "UPDATE books SET language = 'en' WHERE language IS NULL").await;
    step(&db, "3 contract", "ALTER TABLE books ALTER COLUMN language SET NOT NULL").await;
    println!("  old release: {}", old_insert(&db, "Persuasion").await);
    Ok(())
}
'''

TX = '''
use sqlx::{PgPool, Postgres, Transaction};

async fn show(db: &PgPool, when: &str) -> Result<(), sqlx::Error> {
    let r = sqlx::query!(
        r#"SELECT (SELECT copies FROM books WHERE id = 1) AS "copies!", (SELECT count(*) FROM loans) AS "loans!""#
    )
    .fetch_one(db)
    .await?;
    println!("{when}: {} on the shelf, {} lent", r.copies, r.loans);
    Ok(())
}

/// Two writes without a transaction. The second one can fail alone.
async fn lend_loose(db: &PgPool, book: i64, member: Option<&str>) -> Result<(), sqlx::Error> {
    sqlx::query!("UPDATE books SET copies = copies - 1 WHERE id = $1", book).execute(db).await?;
    sqlx::query("INSERT INTO loans (book_id, member, due) VALUES ($1, $2, current_date + 14)")
        .bind(book).bind(member).execute(db).await?;
    Ok(())
}

/// The same two writes, both or none.
async fn lend(db: &PgPool, book: i64, member: Option<&str>) -> Result<(), sqlx::Error> {
    let mut tx: Transaction<'_, Postgres> = db.begin().await?;
    sqlx::query!("UPDATE books SET copies = copies - 1 WHERE id = $1", book).execute(&mut *tx).await?;
    sqlx::query("INSERT INTO loans (book_id, member, due) VALUES ($1, $2, current_date + 14)")
        .bind(book).bind(member).execute(&mut *tx).await?; // an error leaves here, tx is dropped, all is undone
    tx.commit().await
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;
    sqlx::query!("INSERT INTO books (title, copies) VALUES ('Dune', 3)").execute(&db).await?;
    show(&db, "at the start          ").await?;

    let err = lend_loose(&db, 1, None).await.unwrap_err(); // the name was forgotten
    println!("without a transaction: {err}");
    show(&db, "after the failed loan ").await?;

    lend(&db, 1, None).await.unwrap_err();
    show(&db, "failed again, with tx ").await?;
    lend(&db, 1, Some("asha")).await?;
    show(&db, "a good loan, with tx  ").await?;

    let mut tx = db.begin().await?;
    sqlx::query!("UPDATE books SET copies = 0 WHERE id = 1").execute(&mut *tx).await?;
    let inside = sqlx::query_scalar!("SELECT copies FROM books WHERE id = 1").fetch_one(&mut *tx).await?;
    let outside = sqlx::query_scalar!("SELECT copies FROM books WHERE id = 1").fetch_one(&db).await?;
    println!("while tx is open: inside {inside}, outside {outside}");
    drop(tx);
    show(&db, "tx dropped, no commit ").await?;
    Ok(())
}
'''

RACE = '''
use sqlx::{PgPool, postgres::PgPoolOptions};

type Res = Result<bool, sqlx::Error>;

/// Reads the number into Rust, thinks, writes the new number back.
async fn read_then_write(db: &PgPool, lock: bool) -> Res {
    let mut tx = db.begin().await?;
    let sql = if lock { "SELECT copies FROM books WHERE id = 1 FOR UPDATE" } else { "SELECT copies FROM books WHERE id = 1" };
    let copies: i32 = sqlx::query_scalar(sql).fetch_one(&mut *tx).await?;
    if copies == 0 {
        return Ok(false);
    }
    sqlx::query!("UPDATE books SET copies = $1 WHERE id = 1", copies - 1).execute(&mut *tx).await?;
    tx.commit().await?;
    Ok(true)
}

/// Lets the database look and subtract in a single statement.
async fn one_statement(db: &PgPool) -> Res {
    let done = sqlx::query!("UPDATE books SET copies = copies - 1 WHERE id = 1 AND copies > 0").execute(db).await?;
    Ok(done.rows_affected() == 1)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let db = PgPoolOptions::new().max_connections(10).connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;
    sqlx::query!("INSERT INTO books (title, copies) VALUES ('Dune', 0)").execute(&db).await?;

    for way in ["read, then write", "read FOR UPDATE, then write", "one statement"] {
        sqlx::query!("UPDATE books SET copies = 10 WHERE id = 1").execute(&db).await?;
        let tasks: Vec<_> = (0..100)
            .map(|_| {
                let db = db.clone();
                tokio::spawn(async move {
                    match way {
                        "read, then write" => read_then_write(&db, false).await,
                        "one statement" => one_statement(&db).await,
                        _ => read_then_write(&db, true).await,
                    }
                })
            })
            .collect();
        let mut lent = 0;
        for t in tasks {
            lent += t.await?? as i32;
        }
        let left = sqlx::query_scalar!("SELECT copies FROM books WHERE id = 1").fetch_one(&db).await?;
        println!("{way:28} 10 copies, 100 people: {lent} went home with a book, {left} left");
    }
    Ok(())
}
'''

SVC_ERR = '''
use axum::{Json, http::StatusCode, response::{IntoResponse, Response}};
use serde_json::json;

pub enum AppError {
    NotFound,
    NoCopies,
    Taken,
    Invalid(&'static str),
    Busy,
    Internal(sqlx::Error),
}

impl From<sqlx::Error> for AppError {
    fn from(e: sqlx::Error) -> Self {
        match &e {
            sqlx::Error::RowNotFound => AppError::NotFound,
            sqlx::Error::PoolTimedOut => AppError::Busy,
            sqlx::Error::Database(d) if d.is_unique_violation() => AppError::Taken,
            sqlx::Error::Database(d) if d.is_check_violation() => AppError::Invalid("a rule of the table was broken"),
            _ => AppError::Internal(e),
        }
    }
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let (status, message) = match self {
            AppError::NotFound => (StatusCode::NOT_FOUND, "no such book"),
            AppError::NoCopies => (StatusCode::CONFLICT, "all copies are lent"),
            AppError::Taken => (StatusCode::CONFLICT, "this title exists already"),
            AppError::Invalid(m) => (StatusCode::UNPROCESSABLE_ENTITY, m),
            AppError::Busy => (StatusCode::SERVICE_UNAVAILABLE, "too busy, try again soon"),
            AppError::Internal(e) => {
                tracing::error!("database: {e}");
                (StatusCode::INTERNAL_SERVER_ERROR, "something went wrong on our side")
            }
        };
        (status, Json(json!({ "error": message }))).into_response()
    }
}
'''

SVC_STORE = '''
use serde::Serialize;
use sqlx::{PgPool, Postgres, QueryBuilder};

use crate::error::AppError;

#[derive(Serialize, sqlx::FromRow)]
pub struct Book {
    pub id: i64,
    pub title: String,
    pub copies: i32,
}

#[derive(Serialize)]
pub struct Loan {
    pub id: i64,
    pub member: String,
    pub due: String,
}

pub async fn add(db: &PgPool, title: &str, copies: i32) -> Result<Book, AppError> {
    let book = sqlx::query_as!(
        Book,
        "INSERT INTO books (title, copies) VALUES ($1, $2) RETURNING id, title, copies",
        title,
        copies
    )
    .fetch_one(db)
    .await?;
    Ok(book)
}

pub async fn get(db: &PgPool, id: i64) -> Result<Book, AppError> {
    Ok(sqlx::query_as!(Book, "SELECT id, title, copies FROM books WHERE id = $1", id).fetch_one(db).await?)
}

/// A search with filters that may be missing. Fixed pieces of text, values always bound.
pub async fn search(db: &PgPool, title: Option<String>, free: bool) -> Result<Vec<Book>, AppError> {
    let mut q = QueryBuilder::<Postgres>::new("SELECT id, title, copies FROM books WHERE true");
    if let Some(t) = title {
        q.push(" AND title ILIKE ").push_bind(format!("%{t}%"));
    }
    if free {
        q.push(" AND copies > 0");
    }
    q.push(" ORDER BY title LIMIT 50");
    Ok(q.build_query_as().fetch_all(db).await?)
}

/// One copy off the shelf and one loan in the book of loans, both or none.
pub async fn lend(db: &PgPool, book: i64, member: &str, days: i32) -> Result<Loan, AppError> {
    let mut tx = db.begin().await?;
    let taken = sqlx::query!("UPDATE books SET copies = copies - 1 WHERE id = $1 AND copies > 0", book)
        .execute(&mut *tx)
        .await?;
    if taken.rows_affected() == 0 {
        // no row was changed: the book is unknown, or no copy is left
        sqlx::query_scalar!("SELECT id FROM books WHERE id = $1", book).fetch_one(&mut *tx).await?;
        return Err(AppError::NoCopies);
    }
    let loan = sqlx::query_as!(
        Loan,
        r#"INSERT INTO loans (book_id, member, due) VALUES ($1, $2, current_date + $3::int)
           RETURNING id, member, to_char(due - current_date, 'FM999" days"') AS "due!""#,
        book,
        member,
        days
    )
    .fetch_one(&mut *tx)
    .await?;
    tx.commit().await?;
    Ok(loan)
}
'''

SVC_MAIN = '''
mod error;
mod store;

use std::time::Duration;

use axum::{Json, Router, extract::{Path, Query, State}, http::StatusCode, routing::{get, post}};
use error::AppError;
use serde::Deserialize;
use sqlx::{PgPool, postgres::PgPoolOptions};
use store::{Book, Loan};

#[derive(Deserialize)]
struct NewBook {
    title: String,
    copies: i32,
}

#[derive(Deserialize)]
struct NewLoan {
    member: String,
    days: i32,
}

#[derive(Deserialize)]
struct Filter {
    title: Option<String>,
    #[serde(default)]
    free: bool,
}

async fn add(State(db): State<PgPool>, Json(b): Json<NewBook>) -> Result<(StatusCode, Json<Book>), AppError> {
    Ok((StatusCode::CREATED, Json(store::add(&db, &b.title, b.copies).await?)))
}

async fn one(State(db): State<PgPool>, Path(id): Path<i64>) -> Result<Json<Book>, AppError> {
    Ok(Json(store::get(&db, id).await?))
}

async fn list(State(db): State<PgPool>, Query(f): Query<Filter>) -> Result<Json<Vec<Book>>, AppError> {
    Ok(Json(store::search(&db, f.title, f.free).await?))
}

async fn lend(State(db): State<PgPool>, Path(id): Path<i64>, Json(l): Json<NewLoan>) -> Result<(StatusCode, Json<Loan>), AppError> {
    if !(1..=28).contains(&l.days) {
        return Err(AppError::Invalid("days must be between 1 and 28"));
    }
    Ok((StatusCode::CREATED, Json(store::lend(&db, id, &l.member, l.days).await?)))
}

fn app(db: PgPool) -> Router {
    Router::new()
        .route("/books", get(list).post(add))
        .route("/books/{id}", get(one))
        .route("/books/{id}/loans", post(lend))
        .with_state(db)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    tracing_subscriber::fmt().without_time().with_target(false).init();
    let db = PgPoolOptions::new()
        .max_connections(5)
        .acquire_timeout(Duration::from_secs(2))
        .connect(&std::env::var("DATABASE_URL")?)
        .await?;
    sqlx::migrate!().run(&db).await?;''' + SERVE + '''
    axum::serve(listener, app(db)).await?;
    Ok(())
}
'''


def F(main, **more):
    return dict(MIG, **{'src/main.rs': main}, **more)


K.lesson('why', 'A value is not a piece of SQL', fill('''
<p>In the evening the library closes and the librarian goes home. She does not have to remember where the two thousand books are, because the books are on the shelves and the loans are in a thick register. Tomorrow a colleague can open the same register and go on. The service of the last chapter had no register. It kept the shelf in its own memory, and each restart gave every book back.</p>
<p>In this chapter PostgreSQL becomes the register. A <b>database</b> is a program of its own that keeps tables on disk, answers questions about them, and protects them when many ask at once. Our service sends it texts in the language SQL and gets rows back. The picture of the register is good for the memory part, but it fails in one respect. A paper register can be written by one hand at a time. A database is written by hundreds of requests in the same second, and three of the lessons below are only about that.</p>
[[seedb]]
[[seetx]]
<h3>The crate between Rust and the database</h3>
<p>We use <b>sqlx</b>. It is not an <b>ORM</b>, which is a library that hides SQL behind objects. With sqlx you write the SQL yourself, and it does three jobs around it. It speaks the network protocol of PostgreSQL without blocking a thread, so every query is something you can <code>await</code>. It turns rows into Rust structs. And it can ask the database, while your program compiles, whether your SQL is correct. The third job is the reason why many Rust teams choose it, and it gets its own lesson.</p>
<p>Before all that comes the oldest mistake in this field, because it decides how you write every single query from today on.</p>
<h3>The visitor with the strange name</h3>
<p>Somebody looks for a title. The quick way is to put the title into the text of the query with <code>format!</code>, and for <code>Dune</code> it works. The database receives one long text. It cannot know which part of it was written by you and which part was typed by a stranger. In the program below three titles are searched, first glued into the text and then sent as a value.</p>
[[inject]]
<p>Look at the second title. The novel by James Joyce is spelled without an apostrophe, but people type it with one all the time, and nobody wanted to do harm. But the apostrophe ends the text in SQL, so the database read the title <code>Finnegan</code> and after it a loose <code>s</code>, and gave up with a syntax error. Sent as a value, the same title is simply looked up. There are 0 rows because the library does not have it.</p>
<p>Now the third one, by hand. The glued text becomes <code>WHERE title = 'x' OR 'a' = 'a'</code>. The first half is false for every book. The second half asks whether the letter a equals the letter a, which is true for every book. The word OR needs only one of them, so all 3 rows count. The visitor has changed the question, and this is called <b>SQL injection</b>. Here he only counted books. In a query that looks up a login he would be logged in, and in one that deletes he would delete everything.</p>
<h3>Two envelopes instead of one</h3>
<p>The cure is to send the two things apart. The text of the query contains a <b>placeholder</b> such as <code>$1</code>, and <code>bind</code> adds the value for it. Both travel to the database in separate parts of the message. PostgreSQL first reads the text, understands it and makes a plan. Only then does it look at the values, and at that point nothing in them can change the plan any more. An apostrophe in a value is a letter like all others.</p>
<p>This is why the usual advice of cleaning the input is weaker than it sounds. A function that doubles every apostrophe has to be called every time, by everybody, and has to know all the rules of the database. A placeholder needs no cleaning at all. There is nothing to forget, except to use it.</p>
<p>Placeholders also save work. PostgreSQL can keep the plan of a query it has seen on the same connection, and sqlx uses this. If the text is always the same and only the values change, the second call skips the reading and the planning. With glued titles every query is a new text.</p>
<h3>The compiler watches this door</h3>
<p>Since version 0.9 sqlx makes the bad way hard to write. In the first program you may have noticed the odd word <code>AssertSqlSafe</code>. It was needed to get the mistake past the compiler. Without it this happens:</p>
[[glue]]
<p>The message talks about lifetimes, so it needs a translation. A text that you write into the source code has the lifetime <code>'static</code>, which means it exists as long as the program runs. A text made by <code>format!</code> exists only for a moment. The function <code>query_scalar</code> accepts only a text for which the trait <code>SqlSafeStr</code> is implemented, and that is the case for <code>'static</code> texts. So the rule is: SQL that stood in your source code is accepted, and SQL that was put together while running is not. A stranger cannot write into your source code.</p>
<p>The rule is a speed bump and not a wall. With <code>AssertSqlSafe</code> you say that you have checked the text yourself. There are honest uses, for example a table name that you picked from a fixed list in Rust, since a placeholder can stand for a value but never for the name of a table or column. When you see this word in a code review, stop and read the line twice.</p>
<h3>Set up the database and the tool</h3>
<p>You need PostgreSQL and a small command line program named <b>sqlx-cli</b>. The programs find the database through one environment variable, <code>DATABASE_URL</code>. It holds the user, the machine, the port and the name of the database in one line.</p>
[[os]]
<p>What stays from this lesson is one habit. The text of a query comes from you and is fixed. Everything that comes from outside travels as a value beside it.</p>
''', seedb=see('rust', 'rs-db', 'SQL from Rust, the first steps', 'Tables, parameters and a first query. Read it if you have never used a database from Rust.'),
 seetx=see('sql', 'sql-transactions', 'Transactions in the SQL subject', 'Isolation levels and locks in depth. This chapter explains what you need as it goes.'),
 inject=prog('inject', F(INJECT), pg=True, notes={'src/main.rs': {'PgPool::connect': 'Opens connections to the database named in DATABASE_URL.', 'let glued = format!': 'The title becomes part of the SQL. This is the mistake.', 'AssertSqlSafe(glued)': 'Tells sqlx to accept a text made while running. Without it the line does not compile.', '= $1").bind(title)': 'The placeholder and, sent apart from it, the value.'},
   'migrations/20261201090000_books.sql': {'GENERATED ALWAYS AS IDENTITY': 'The database counts the ids. In Rust they are an i64.', 'UNIQUE': 'No title twice, also when two requests arrive together.', 'CHECK (copies >= 0)': 'A rule that holds whatever the program does.'}}, only=['migrations/20261201090000_books.sql', 'src/main.rs'], title='Three titles, glued and bound'),
 glue=prog('glue', F(GLUE), [('cargo build -q', 'cargo build')], pg=True, want_error=True, only=['src/main.rs'], notes={'src/main.rs': {'query_scalar(sql.as_str())': 'The text lives only in this function, so sqlx refuses it.'}}, sub=[(r'\n.*could not compile.*', '')], title='Glued SQL does not compile'),
 os=ossteps('Install PostgreSQL 16 and sqlx-cli',
    '<ol><li>With Homebrew from brew.sh: <code>brew install postgresql@16</code>, then <code>brew services start postgresql@16</code>.</li><li>Make a database with <code>createdb library</code>. If the command is not found, brew printed the line that adds it to your PATH.</li><li><code>cargo install sqlx-cli --version 0.9.1 --no-default-features --features postgres</code></li><li>Put <code>DATABASE_URL=postgres://localhost/library</code> into a file named <code>.env</code> in the project, for the macros and the tool. For the running program type <code>export DATABASE_URL=postgres://localhost/library</code>.</li></ol>',
    '<ol><li>Run the PostgreSQL 16 installer from postgresql.org and keep the password you choose.</li><li>Open SQL Shell (psql) and type <code>CREATE DATABASE library;</code></li><li>In PowerShell: <code>cargo install sqlx-cli --version 0.9.1 --no-default-features --features postgres</code></li><li><code>$env:DATABASE_URL = "postgres://postgres:YOURPASSWORD@localhost/library"</code> in the window where you run cargo.</li></ol>',
    '<ol><li>Ubuntu or Debian: <code>sudo apt install postgresql</code>. Any version from 14 on will do for this chapter.</li><li><code>sudo -u postgres createuser --superuser $USER</code>, then <code>createdb library</code>.</li><li><code>cargo install sqlx-cli --version 0.9.1 --no-default-features --features postgres</code></li><li><code>export DATABASE_URL=postgres:///library?host=/var/run/postgresql</code></li></ol>',
    '<ol><li>In the Linux development environment follow the Debian steps.</li></ol>')),
 kw=['sqlx', 'PostgreSQL', 'SQL injection', 'placeholder', 'bind', 'AssertSqlSafe', 'SqlSafeStr', 'DATABASE_URL', 'sqlx-cli', 'setup'])

K.lesson('pool', 'A few connections for many requests', fill('''
<p>A lake has a boat hire with three boats. Twelve people come in the same hour. Nobody builds nine more boats for them. They take turns, a returned boat goes out again at once, and it is still wet when the next one steps in. And after twenty minutes at the jetty some people say that this is enough and go for an ice cream.</p>
<p>The boats are <b>connections</b>. A connection is an open line between our program and the database, over which one query at a time can travel. The jetty is the <b>pool</b>, a small set of open connections that the handlers borrow and give back. The comparison is close, with one difference that hurts. A person who keeps a boat too long can be seen from the shore. A handler that keeps a connection too long is invisible, and you only notice that all others are waiting.</p>
<h3>Why not open one for each request</h3>
<p>Opening a connection takes several steps: the network handshake, often encryption, the check of the password, and then PostgreSQL starts a whole process of its own for this one line. On one machine that is a few milliseconds, over a network easily more. The query itself often needs less than one. A service that opens a line for each request spends most of its time on greetings.</p>
<p>The other limit is on the side of the database. Each of these processes needs memory, and PostgreSQL allows only 100 of them by default, for all programs together. If 300 requests each open their own line, 200 of them get an error at the moment when you need them most.</p>
<p>So the pool keeps a few lines open and lets the requests take turns. In sqlx this happens without any ceremony. When you write <code>.fetch_one(&amp;db)</code>, the pool lends a connection to this one query and takes it back when the row has arrived.</p>
[[viz]]
<p>In the animation the waiting time appears on its own as soon as there are more handlers than connections. With 6 handlers, 3 connections and 200 ms per query there are two rounds, and the last answer comes after 400 ms, although its own query took 200. Make the query slower and the last ones reach the limit of their patience. This limit is the most important number of the pool, and the next program shows why.</p>
[[pool]]
<p>First the good case. Six tasks each ask the database to sleep for 200 ms, and three connections serve them in two rounds, about 400 ms in all. The line below it says that 3 connections are open and all of them are idle, so they are kept for the next queries. The program waits a short moment before it counts, because a connection is handed back by a small task of its own. Without this pause you may see a smaller number. Such counters are good for a chart and bad for a decision.</p>
<p>Then the accident. The program borrows all three connections by hand with <code>acquire</code> and keeps them. The next query has nobody to travel with. It waits for 500 ms and gets the error <code>PoolTimedOut</code>. This text will meet you in your career, and most people read it wrong. It does not say that the database is slow or gone. It says that all connections of this program were in use for the whole time. As soon as the three are dropped, everything works again.</p>
<h3>Where connections disappear to</h3>
<p>In a real service nobody calls <code>acquire</code> three times and forgets it. It happens in a quieter way. A handler opens a transaction, and a transaction keeps its connection until it ends. In the middle of it the handler calls another service over the network, which takes two seconds today. With ten such requests a pool of ten is empty, and the other routes stand still although the database has nothing to do. The rule from the last chapter comes back in a new form: do the slow things first, then borrow.</p>
<p>There is an even worse form. A handler holds one connection and asks the pool for a second one. When as many handlers do this as there are connections, each of them holds one and waits for one, and nobody can go on until the time limit ends it. Inside a transaction, give every query the transaction and never the pool.</p>
<h3>How large should the pool be</h3>
<p>The first idea is always to take more. But more lines do not make the disk or the processor of the database faster. Do the calculation first. If a query needs 5 ms, one connection manages 200 of them in a second, and ten manage 2,000. Very few services need more than that. Then count from the other side: the pool belongs to one running copy of your program. With 6 copies and 20 connections each you can reach 120, and the server allows 100.</p>
[[code]]
<p>The defaults of sqlx are 10 connections and 30 seconds of patience. Thirty seconds are too long for a web request, since the person has reloaded the page three times by then. We take 2 or 3 seconds and answer with status 503, which means "not now, try again". The other defaults are good: a connection that nobody has used for 10 minutes is closed, each one is replaced after 30 minutes, and before a connection is lent, the pool checks that it is still alive.</p>
<p>Inside, the pool is a queue of idle connections and a counter of free places. <code>PgPool</code> itself is only a pointer to this structure. That is why the program calls <code>db.clone()</code> without fear, and why the pool can go straight into the state of Axum. All clones share the same boats. Make one pool when the program starts. A pool made inside a handler is a mistake that you will see in the wild: it opens new lines for every request and has all the costs we wanted to avoid.</p>
<h3>Signs in production</h3>
<p>Watch how long requests wait for a connection. If this number grows while the queries themselves stay fast, somebody holds connections too long. If the queries are slow, the database needs help, usually an index, and a larger pool would only move the queue to the other side. The course on System Design has a chapter about queues that explains why a system near its limit becomes slow so suddenly. It is worth reading and not needed here.</p>
<p>In short: few connections, short loans, and a short wait with a clear answer at the end of it.</p>
''', viz=viz('axvpool'),
 pool=prog('pool', F(POOL), pg=True, only=['src/main.rs'], notes={'src/main.rs': {'.max_connections(3)': 'At most three lines to the database.', '.acquire_timeout': 'How long a query waits for a free one.', 'let db = db.clone()': 'Copies a pointer. All clones use the same three connections.', 'let kept = [': 'Borrowed by hand and not given back.', 'drop(kept)': 'Dropping a connection returns it to the pool.'}}, title='Six queries on three connections, and then none left'),
 code=show('A pool for one copy of the service', 'let db = PgPoolOptions::new()\n    .max_connections(10)\n    .acquire_timeout(Duration::from_secs(2))\n    .connect(&database_url)\n    .await?;', {2: 'Times the number of copies this must stay below the limit of the server.', 3: 'Then the error PoolTimedOut, which our error type turns into 503.', 5: 'connect opens one connection at once, so a wrong address stops the program at the start and not at the first visitor.'})),
 kw=['pool', 'PgPool', 'PgPoolOptions', 'max_connections', 'acquire_timeout', 'PoolTimedOut', '503', 'connection leak', 'idle_timeout'])

K.lesson('checked', 'The compiler reads your SQL', fill('''
<p>A tailor who is careful holds the measure to the window before she cuts the curtain. If the numbers do not fit she calls you, and you lose five minutes. A tailor who is not careful cuts first. Then the curtain hangs in your room, a hand too short, and the guests are already coming.</p>
<p>SQL inside a program is normally the second tailor. To the Rust compiler the query is only a text, and it would accept a poem in its place. A misspelled column shows itself when the line runs for the first time. If the line belongs to a rare case, that may be weeks later, at night, for a customer. sqlx has macros that measure first. The picture has a limit that we come back to: the window that was measured must be the window where the curtain will hang.</p>
<h3>Two mistakes, both found before the program exists</h3>
<p>The functions of the last lessons had names such as <code>query_scalar</code>. With an exclamation mark they become macros. A <b>macro</b> is code that runs inside the compiler and writes other code. Here are two queries with one mistake each.</p>
[[typo]]
<p>The first message says that column "titel" does not exist. This is a sentence of PostgreSQL and not of Rust. The macro has sent the text to the database, and the database has refused it. The remark about line 3729 is a line in the source code of PostgreSQL, so do not search for it in your file. The place in your file is in the line with the arrow.</p>
<p>The second message is a normal type error, and that makes it even more interesting. The column <code>copies</code> has the type <code>int</code>. PostgreSQL told the macro, the macro wrote Rust code that wants an <code>i32</code> for <code>$2</code>, and the ordinary type check found a text there. Nobody had to write the rule for it.</p>
[[viz]]
<p>The animation shows the path of one query. The text goes to the database with the request to describe it. PostgreSQL parses it, finds the tables, and answers with the names and types of the columns and of the placeholders. It never runs it, so even a <code>DELETE</code> does no harm while compiling. Then the macro writes a struct or a value with matching Rust types. Try the typing mistake, and after that try <code>count(*)</code>, which leads to the next point.</p>
<h3>The macros at work</h3>
<p>There are three you will use daily. <code>query_as!</code> fills a struct of yours, <code>query!</code> invents a struct with one field per column, and <code>query_scalar!</code> returns a single value. The program below uses all three, and also a question for a book that is not there.</p>
[[checked]]
<p>Follow the second query. No book has more than 10 copies, so the question is about an empty set. The number of books is 0. The sum is <code>None</code>, and so is the largest value. The database says <b>null</b> here, which means that there is no value, and that is a different thing from zero. Rust has no null, so sqlx uses <code>Option</code>, and the compiler forces you to think about the empty case. In a language without this, the null travels on until something breaks far away from its source.</p>
<p>For a plain column the database knows whether null is possible, because the table says <code>NOT NULL</code>. For the result of a calculation such as <code>count(*)</code> it promises nothing, although we know that a count always has a value. So sqlx is careful and gives an <code>Option</code>. With <code>AS "books!"</code> you add your own promise, and the field becomes a plain <code>i64</code>. The quotes belong to SQL, since a name with an exclamation mark needs them. The opposite exists as well: <code>AS "name?"</code> says that a value may be missing.</p>
<p>If you promise wrongly, the program does not crash. The query returns an error that says that a null was found where none was expected. It is still an error at night, so write the exclamation mark only when you can say why.</p>
<p>There is one more trap in the types. The struct field for an <code>int</code> column is an <code>i32</code>, and for <code>bigint</code> it is an <code>i64</code>. If you write <code>u32</code> because copies are never negative, the macro refuses, since PostgreSQL has no unsigned numbers. Take the signed type and let the table check the rule.</p>
<h3>How many rows do you expect</h3>
<p>The ending of the call says what is normal. <code>fetch_one</code> wants a row and treats none as the error <code>RowNotFound</code>. <code>fetch_optional</code> gives an <code>Option</code>, so no row is a normal answer. <code>fetch_all</code> collects everything into a <code>Vec</code>, and because it collects everything, the query should have a <code>LIMIT</code>. <code>execute</code> is for writes and tells you how many rows were changed. That last number will save us in the lesson on races.</p>
[[table]]
<h3>What it costs, and where it cannot help</h3>
<p>The compiler now needs a database with the right tables. That is one more thing to start before you can work, and the next lesson shows how a build machine does without. Each macro also asks one question over the network, so a large project compiles a little slower when many queries have changed.</p>
<p>The check compares your query with the tables of the database that was asked, which is the one on your desk. If the tables in production look different, the finished program fails there with the very error you believed to be impossible. The macro measured a window, and the curtain hangs in another house. What keeps the two the same are migrations, and they come next.</p>
<p>A query whose text is only known at run time cannot be checked either. A search form with four optional filters is the usual example. For this case there is the <code>QueryBuilder</code>, and we use it in the last lesson of the chapter.</p>
<p>One belief is worth correcting. Many think that the macros protect against injection while the plain functions do not. Both send the values apart from the text, and both are safe when you use placeholders. What the macros add is the check of names and types.</p>
<p>Use the macros wherever the text of the query is fixed. A wrong query then costs you five minutes on your own desk.</p>
''', viz=viz('axvcheck'),
 typo=prog('typo', F(TYPO), [('cargo build -q', 'cargo build')], pg=True, want_error=True, only=['src/main.rs'], notes={'src/main.rs': {'SELECT titel': 'The column is called title.', '"three")': 'The column copies is a number.'}}, sub=[(r'\n.*could not compile.*', '')], title='Two wrong queries'),
 checked=prog('checked', F(CHECKED), pg=True, only=['src/main.rs'], notes={'src/main.rs': {'sqlx::migrate!()': 'Creates the tables. The next lesson explains it.', 'let dune = sqlx::query_as!': 'The field names of Book must match the column names.', 'AS "books!"': 'We promise that this is never null.', '.fetch_optional': 'None instead of an error when there is no row.', 'let copies: i32 = sqlx::query_scalar!': 'One value, not a struct with one field.'}}, title='Three macros and an empty answer'),
 table=table(['Ending', 'Gives you', 'No row means'], [['<code>fetch_one</code>', 'the row', 'the error RowNotFound'], ['<code>fetch_optional</code>', 'an Option', 'None'], ['<code>fetch_all</code>', 'a Vec', 'an empty Vec'], ['<code>execute</code>', 'the number of changed rows', '0 rows changed']])),
 kw=['query!', 'query_as!', 'query_scalar!', 'compile time', 'null', 'Option', 'fetch_one', 'fetch_optional', 'fetch_all', 'RowNotFound', 'column override'])

K.lesson('migrate', 'Changing the tables while people use them', fill('''
<p>An old house has a binder in which every change is noted. In 1974 a wall was removed, in 1991 the pipes were moved. Somebody who wants to build the same house again can follow the binder from the first page to the last. And nobody ever tears out the page of 1991 to write it more nicely, since the pipes in the real house would not move with it.</p>
<p>The tables of a database also change over the years, and such a noted change is a <b>migration</b>. It is a small SQL file with a time in its name, and the folder <code>migrations</code> is the binder. The picture is right about the order and about not tearing out pages. It is wrong about one thing. A house is empty while the builders work. Your database is full of people, and the second half of this lesson is about them.</p>
<h3>The binder in practice</h3>
<p>Without migrations each developer has a slightly different database. Somebody added a column by hand on Tuesday, told two colleagues and forgot the third. In production the column is missing, and nobody can say which other ones are. With migrations each database can answer the question which pages it has seen. The command <code>sqlx migrate add loans</code> makes a new empty file with the current time in its name. You write the SQL into it, and then:</p>
[[migrate]]
<p>The first command applied both files, in the order of their names. The list shows both as installed. The second <code>run</code> printed nothing, because there was nothing to do. The database keeps its own list in a table named <code>_sqlx_migrations</code>, so running the command ten times is harmless.</p>
<p>Between the last two commands we changed the old file. We edited <code>&gt;= 0</code> to <code>&gt;= 1</code>, as if somebody wanted to improve the page of 1991. The tool refused. For every applied file it stores a <b>checksum</b>, a short number computed from the content, and this one no longer fits. The refusal looks like pedantry and is a favour. The change in the file would never reach a database that had already run it, so from that day on a new database and an old one would differ. When something in an old migration is wrong, add a new one that repairs it.</p>
<h3>Who runs them</h3>
<p>The macro <code>sqlx::migrate!()</code> puts all files into your program while it compiles, and <code>.run(&amp;db)</code> applies the missing ones. In our service this happens at the start, before the port opens. If three copies start at the same moment, only one works. sqlx takes a lock in PostgreSQL first, and the others wait and then find nothing to do. For a small team this is a good way. Larger teams often run the migrations as a separate step before the release, with a database user that may change tables, while the service itself may not.</p>
<h3>Building without a database</h3>
<p>The checked queries need a database while compiling, and a build machine often has none. So sqlx can write down what it has learned. The command <code>cargo sqlx prepare</code> stores one small file per query in the folder <code>.sqlx</code>.</p>
[[offline]]
<p>Read the file. It contains the text of the query, the column <code>n!</code> with the type Int8, and one parameter of type Int4. This is the answer the macro would have got from the database. With <code>SQLX_OFFLINE=true</code> the macro reads it from the folder, and the last build finished with no database in sight. Put the folder into version control together with the migrations. When you change a query and forget to prepare again, the build says that it has no cached data for this query. The command <code>cargo sqlx prepare --check</code> finds this in the automatic tests.</p>
<h3>Two programs at the same time</h3>
<p>Now to the people in the house. The library wants to store a language for each book, and the column must not be empty. The obvious migration is one line with <code>NOT NULL</code>. But a new release does not replace the old one in an instant. For some minutes both run, and the old program knows nothing about languages. The program below plays this day. The function <code>old_insert</code> does what the old release does.</p>
[[expand]]
<p>The change in one step was refused at once, since the old book has no language. A default value would get you past this error, and sometimes that is fine. Here it would claim something about books that nobody has checked.</p>
<p>The patient way has three steps. First <b>expand</b>: add the column and allow it to be empty. The old release goes on working and does not notice. Then <b>fill</b>: give the existing rows a value. Then <b>contract</b>: demand that the column is never empty. In our run the contract step failed at first, and it is worth seeing why. After the fill the old release had added one more book, with an empty language. The order that works is to expand, to switch everybody to the new release that writes the language, to fill, and only then to contract. The last line proves the point. Once the rule is in force, an insert from the old release fails, so the old release must be gone by then.</p>
[[viz]]
<p>In the animation you can try the two impatient plans. The one in a single step even succeeds when the table is empty. That is why such a migration passes on your laptop and fails on the evening of the release.</p>
<p>It is more work: two or three releases instead of one. For a tool that five colleagues use, stop it for a minute, change the table and start it again. For a service that must stay up, there is no shortcut. Removing or renaming a column goes the same way in the other direction. First no program uses it any more, then you drop it.</p>
<h3>When large tables stop everything</h3>
<p>To add an empty column takes a moment, however large the table is. Other changes are slow, because PostgreSQL has to look at every row, and while it does, it may lock out all writers. A normal <code>CREATE INDEX</code> on a table with fifty million rows can stop all loans for minutes. PostgreSQL has <code>CREATE INDEX CONCURRENTLY</code> for this. It must not run inside a transaction, and sqlx normally wraps each migration in one, so the file has to start with the line <code>-- no-transaction</code>. Also fill large tables in pieces of a few thousand rows, not in one statement that holds all its locks until the end.</p>
[[story]]
<p>A binder describes how the house was built, and it cannot bring back the furniture. Migrations are no backup. Make backups with a tool made for it, and practise the return, since a backup that nobody has restored is only a hope.</p>
<p>To take along: change tables only through files, never touch a file that has run, and split a change that the old program could not live with.</p>
''', viz=viz('axvmig'),
 migrate=prog('migrate', F(OFFLINE), ['sqlx migrate run', 'sqlx migrate info', 'sqlx migrate run', ("sed -i 's/>= 0/>= 1/' migrations/20261201090000_books.sql; sqlx migrate run; true", 'sqlx migrate run      # after an edit of the first file')], pg=True, only=['migrations/20261202090000_loans.sql'], sub=[(r'\(\d+[\d.]*(ms|µs|s)\)', '(a few ms)')], notes={'migrations/20261202090000_loans.sql': {'REFERENCES books (id)': 'A loan can only belong to a book that exists.', 'CREATE INDEX': 'PostgreSQL makes no index for a reference on its own. Without it, finding the loans of a book reads the whole table.'}}, title='The tool sqlx and its list'),
 offline=prog('offline', F(OFFLINE), [('cargo build -q; cargo sqlx prepare 2>&1 | tail -1', 'cargo sqlx prepare'), ('ls .sqlx | cut -c1-20 | sed "s/$/....json/"', 'ls .sqlx'), 'cat .sqlx/*.json', ('touch src/main.rs; env -u DATABASE_URL SQLX_OFFLINE=true cargo build 2>&1 | tail -1', 'SQLX_OFFLINE=true cargo build')], pg=True, only=['src/main.rs'], sub=[(r'in \d+[\d.]*s', 'in a few seconds')], notes={'src/main.rs': {'sqlx::migrate!().run': 'Applies the files that this database has not seen.', 'AS "n!"': 'You find this name again in the file below.'}}, title='What the macro learned, written down'),
 expand=prog('expand', F(EXPAND), pg=True, only=['src/main.rs'], notes={'src/main.rs': {'async fn old_insert': 'The old release. It names only the columns it knows.', "sql: &'static str": 'Our own fixed text, so sqlx accepts it.', '"all at once"': 'The step that everybody tries first.', '"1 expand  "': 'The column may be empty for now.'}}, title='One column, two releases'),
 story=story('GitLab and the backups that were not there', '31 January 2017, GitLab', '<p>Late in the evening an engineer worked on a problem with the copying between two database servers. He removed the data folder on the wrong one, the primary. He stopped it after a second or two, and about 300 GB were gone. Then the team looked for a backup. The nightly dumps did not exist, since the script used the program pg_dump of version 9.2 and the server was version 9.6. The mails about the failure had been refused by the mail server, so nobody knew. A copy taken by hand about six hours earlier saved most of it. The site was down for about 18 hours, and the changes of six hours were lost.</p>', 'https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/')),
 kw=['migration', 'sqlx migrate add', 'sqlx migrate run', '_sqlx_migrations', 'checksum', 'cargo sqlx prepare', 'SQLX_OFFLINE', '.sqlx', 'expand and contract', 'NOT NULL', 'CREATE INDEX CONCURRENTLY', 'GitLab', 'backup'])

K.lesson('tx', 'Two changes that belong together', fill('''
<p>Asha comes to the desk with <i>Dune</i>. The librarian takes the book from the counter and hands it over, and she is just about to write the loan into the register when the telephone rings. When she is back, Asha has left. The shelf says that a copy is missing, the register says that nobody has one. In the evening the numbers do not add up, and there is no way to find out why.</p>
<p>To lend a book, our service has to change two tables. One copy goes off the shelf and one loan is added. Between the two anything can happen: the second query fails, the network breaks, somebody restarts the server. A <b>transaction</b> is a bracket around several statements. The database promises that either all of them count or none. The librarian has nothing like it. She cannot make the last five minutes undone, and a database can.</p>
<h3>Watch a copy disappear</h3>
<p>We start with three copies and no loans, so the sum is three. In the first attempt the name of the member was forgotten. The program runs the same two writes first without the bracket and then with it. At the end it opens one more transaction and looks at the same number from inside and from outside.</p>
[[tx]]
<p>Follow the numbers. At the start there are 3 on the shelf and 0 lent. The function without a transaction takes a copy, and this counts at once. Then the insert fails, because the column <code>member</code> must not be null. Afterwards there are 2 on the shelf and still 0 lent, and 2 plus 0 is not 3. No later error will ever point to this moment. Such losses come to light at the stocktaking, months later.</p>
<p>The same accident inside a transaction leaves 2 and 0, so nothing more was lost. The good loan then changes both numbers together, to 1 and 1. The missing copy from the first accident stays missing, since a transaction protects only what happens inside it.</p>
[[viz]]
<p>The animation shows why this works. After <code>begin</code> there are two views of the numbers. Our changes appear only in our own view, and everybody else sees the state from before. With <code>commit</code> our view becomes the view of all, in a single instant. Without <code>commit</code> it is thrown away, and this is called a <b>rollback</b>. The last part of the program shows the two views for real: inside the open transaction the shelf has 0 copies, outside it still has 1.</p>
<h3>Where is the rollback in our code</h3>
<p>Nowhere, and that is the best part. Look at the function <code>lend</code>. After the insert stands a question mark. If the insert fails, the function returns at this point, and the variable <code>tx</code> goes out of scope. In Rust a value that goes out of scope is <b>dropped</b>, and its type may run some code at this moment. sqlx uses this. A <code>Transaction</code> that is dropped without a commit is rolled back.</p>
<p>So you do not need to think about each way out of the function. A question mark, an early return, a panic, or a time limit layer that throws away the whole handler: in every case <code>tx</code> is dropped. In languages without this you have to write the rollback into each error branch, and the one that is forgotten leaves a transaction open. In detail, dropping cannot wait for the network, so sqlx only notes the rollback and sends it before the connection is used the next time. If you want to be sure that it has happened at a certain point, call <code>tx.rollback().await</code> yourself.</p>
<p>The mistake has moved to a different place. If you forget <code>commit</code>, everything seems to work. The queries succeed, the handler answers 201, and all changes vanish without an error. The compiler warns you only if you never use <code>tx</code> at all. A test that reads the row after the request finds this in a second.</p>
<h3>The strange star</h3>
<p>The queries are run with <code>&amp;mut *tx</code>, and everybody stumbles over it once. A query needs a connection. The transaction owns one, and <code>*tx</code> reaches through to it. The <code>&amp;mut</code> lends it for the length of one query. It must be <code>mut</code> because one connection can do only one thing at a time, and Rust makes sure that nobody runs two queries on it together.</p>
<p>It is also important what you do not write. If one of the queries inside says <code>.execute(db)</code> with the pool, it compiles, and it runs on another connection, outside the bracket. It then does not see the changes made so far, and it stays when the rest is rolled back. When a function shall be part of a transaction, give it a <code>&amp;mut PgConnection</code> as argument and not the pool. Then it cannot get this wrong.</p>
<h3>What belongs inside</h3>
<p>Only the statements that must stand or fall together, and nothing that waits. As long as the transaction is open, it keeps a connection of the pool, and all rows it has changed are locked for other writers. If you send a mail in the middle, which takes a second, then everybody who wants the same book waits for the mail server. There is a second reason not to do it: a rollback cannot call back a mail. A common solution writes the wish to send a mail into a table, inside the same transaction, and a worker sends it later. We build exactly that in the last chapter of this part.</p>
<p>A single statement needs no bracket. PostgreSQL treats each one as a small transaction, so an <code>UPDATE</code> that changes a thousand rows changes all or none. People who come from other systems often wrap every query out of caution. That costs two extra trips to the database and gains nothing.</p>
<p>There is one more thing a transaction does not do, and many believe it does. It makes your changes complete, but it does not make you alone in the database. Two transactions can run at the same time and both see the last copy. That is the subject of the next lesson.</p>
<p>To take along: <code>begin</code>, then all writes on <code>&amp;mut *tx</code>, then <code>commit</code>. All other ways out of the function undo everything.</p>
''', viz=viz('axvtx'),
 tx=prog('tx', F(TX), pg=True, only=['src/main.rs'], notes={'src/main.rs': {'async fn lend_loose': 'Each query takes some connection from the pool and counts at once.', 'db.begin().await?': 'Borrows one connection and opens the transaction on it.', '// an error leaves here': 'No rollback in sight. Dropping tx does it.', 'tx.commit().await': 'The only way to make it count.', 'let outside': 'On another connection, so it sees the old number.', 'drop(tx);': 'The same as leaving the function early.'}}, title='A lost copy, and how to keep it')),
 kw=['transaction', 'begin', 'commit', 'rollback', 'drop', 'atomic', '&mut *tx', 'PgConnection', 'forgotten commit'])

K.lesson('race', 'Two people and the last copy', fill('''
<p>Two friends share a flat. Both look into the fridge in the morning and see one egg. Both plan an omelette for the evening. Nobody lied and nobody made a mistake, and still one of them will go hungry. Each of them acted on something that was true when he looked and no longer true when he cooked.</p>
<p>In a service this is called a <b>race</b>. The result depends on who happens to be faster. With one user it never appears. With forty at a time it is a question of days. The flat has a remedy that a service lacks: the friends can talk. Two requests know nothing of each other, they may even run on different machines. The only place where they meet is the database, and so the decision has to be made there.</p>
<h3>How a correct program goes wrong</h3>
<p>The natural way to lend a copy has three steps. Read the number of copies. If it is zero, say no. Otherwise write back the number minus one. All of it stands in a transaction, so it looks safe. Now let two requests go through it together and take the last copy.</p>
[[viz]]
<p>With the setting for read and then write, both read 1. The first writes 0 and commits. The second also calculates 1 minus 1 and writes 0. Two people have a loan and there was one copy. The database has done nothing wrong here. Each transaction was complete, and each one wrote what it was told to write.</p>
<p>Why does the transaction not help? By default PostgreSQL works with the level <b>read committed</b>. Each statement sees everything that was committed before this statement began. The second request read before the first had committed, so it saw the old number. Nobody tells it later that its number is out of date.</p>
<h3>A hundred people and ten copies</h3>
<p>The program below lets 100 tasks run for a book with 10 copies, over a pool of 10 connections, in three different ways. Ten people should go home with a book.</p>
[[race]]
<p>Read the first line of the output. Far more than ten people went home, and each of them has a loan for one of ten copies. The number is different each time you run it, because it depends on tiny differences in timing. The shelf shows 0, which looks perfectly healthy. This is what makes races so expensive. There is no error in the log, a test with one user is green, and the first sign is an angry person at the desk.</p>
<p>The second way adds two words to the query, <code>FOR UPDATE</code>. They mean: give me this row and lock it, because I am going to change it. A <b>lock</b> on a row lets one transaction pass, and all others that also ask for the lock wait until it has ended. When the second one gets its turn, it reads the new number. Exactly 10 went home.</p>
<p>The third way does without the reading. The statement says to subtract one from the copies of book 1, if there are more than zero. Looking and changing happen inside the database in one step, and no second request can get in between. The answer is the number of changed rows. One row means that you have the copy, and zero rows means that there was none. Again exactly 10.</p>
<h3>What happens in the third way when two arrive together</h3>
<p>It is worth knowing in detail, because it is not magic. The first <code>UPDATE</code> locks the row while it changes it. The second finds the lock and waits. When the first has committed, PostgreSQL takes the new version of the row and checks the condition <code>copies &gt; 0</code> once more. If it no longer holds, the row is left out, and the result is zero rows. This second check is the reason why the condition has to stand inside the statement and not in an <code>if</code> in Rust.</p>
<h3>Which way to take</h3>
<p>Use one statement whenever the rule fits into it. It is the shortest, it needs one trip to the database, and the lock is held only for a moment. Take <code>FOR UPDATE</code> when Rust has to think in between, for example when the number of loans a member may have depends on several tables. Keep this thinking short, since all others are waiting. If one loan holds the lock for 40 ms, only 25 people per second can take the same book, whatever hardware you buy.</p>
[[table]]
<p>With two locks a new danger appears. One request locks book 1 and wants book 2, another has locked book 2 and wants book 1. Both wait forever. This is called a <b>deadlock</b>. PostgreSQL notices it after about a second and ends one of the two with an error. The remedy is an order that all follow, for instance always the smaller id first.</p>
<p>Often the best guard is a rule in the table itself. We gave the title the word <code>UNIQUE</code>, so two requests can never both add <i>Dune</i>, and no code had to be written for it. First asking whether the title exists and then inserting it would be the same race again. Insert, and look at the error. The rule <code>CHECK (copies &gt;= 0)</code> is a second net. If somebody writes a careless <code>UPDATE</code> one day, the database refuses the negative number.</p>
<h3>Why not a lock in Rust</h3>
<p>The last chapter had an <code>RwLock</code> around the shelf, and it did prevent double loans. It is tempting to put a <code>Mutex</code> around the database call. In a single process it even works. But next month a second copy of the service runs on another machine, with its own Mutex that knows nothing of the first. A lock in memory protects memory. What is in the database must be protected by the database.</p>
<p>Another belief is that a stricter isolation level ends all of this. PostgreSQL offers <b>serializable</b>, in which transactions behave as if they had run one after the other. It does that by ending some of them with an error, code 40001, and your program has to run these again from the start. For complicated rules over many rows that is a good tool. For the last copy of a book it is more than you need.</p>
<p>A sentence to look for in every code review: we read a value, decide in Rust, and write it back. Whenever you see it, ask who else could have been there in between.</p>
''', viz=viz('axvrace'),
 race=prog('race', F(RACE), pg=True, only=['src/main.rs'], notes={'src/main.rs': {'FOR UPDATE"': 'The same query with a lock on the row.', 'if copies == 0': 'A decision on a number that may be old.', 'copies - 1)': 'Writes a number that was calculated in Rust.', 'AND copies > 0"': 'The condition is part of the change.', 'rows_affected() == 1': 'Did we get the copy?', '.max_connections(10)': 'Up to ten loans really run at the same time.'}}, title='Ten copies, a hundred people'),
 table=table(['Way', 'Use it when', 'Watch out for'], [['One statement with the condition', 'the rule fits into SQL', 'check the number of changed rows'], ['SELECT FOR UPDATE', 'Rust has to decide in between', 'short transactions, one order for all locks'], ['UNIQUE or CHECK in the table', 'something must never happen', 'turn the error into a clear answer'], ['Serializable', 'the rule covers many rows', 'repeat the transaction on error 40001']])),
 kw=['race condition', 'lost update', 'read committed', 'FOR UPDATE', 'row lock', 'rows_affected', 'deadlock', 'UNIQUE', 'CHECK', 'serializable', '40001'])

K.lesson('service', 'The library with a register', fill('''
<p>After a renovation the library opens again. For the visitors not much has changed. They fill in the same slips at the same desk. Behind the desk there is now a room with a register, and only two people go in there. The colleague at the desk does not need to know how the register is sorted.</p>
<p>We give the program the same shape. The handlers stay at the desk, read requests and write answers. A module named <code>store</code> is the room behind it, and all SQL lives there. A third module translates errors. The comparison breaks at one point. In the library the wall is made of stone. In a program the wall is only an agreement, and it holds as long as nobody writes a query into a handler because it is quicker today.</p>
<h3>Why the wall pays off</h3>
<p>Imagine the opposite, with the SQL in the handlers. Four routes need the copies of a book, so the query stands in the program four times. Then the language comes in, and you change three of them. With a module there is one function <code>get</code>, and all four use it. Such a function can also be called from a test or from a command line tool, where no HTTP request exists. And someone who reads the handler sees in one line what happens, and looks up the how only when it matters.</p>
<p>You do not need more layers than this. Some projects add a service, a repository, an interface for each, and a set of structs that are copied from one to the next. For a program with ten routes this is a lot of walking between rooms. Two modules are enough, and you can split later when one of them becomes hard to read.</p>
<h3>Errors of the database become answers</h3>
<p>Here is the whole service. Read <code>error.rs</code> first. The question mark in <code>store.rs</code> turns every <code>sqlx::Error</code> into an <code>AppError</code>, and the function <code>from</code> decides what it means.</p>
[[service]]
<p>The decision needs some care, because a database error can be the fault of three different parties. A broken <code>UNIQUE</code> rule means that the client sent a title that we already have, so the answer is 409. The client can fix this. A row that is not there becomes 404. A pool that is empty becomes 503, and the client may come back later. For all the rest we are to blame. The details go into the log and the client gets a harmless 500, exactly as in the last chapter.</p>
<p>Now go through the requests. <i>Dune</i> with one copy is created and has the id 1. The second attempt gets 409. For <i>Ulysses</i> with minus one copies no Rust code had looked at the number. The rule in the table caught it, and the answer is 422.</p>
<p>Then the loans. Asha gets the only copy of <i>Dune</i> for 14 days. Ravi comes later and gets 409, all copies are lent. For book 9 the answer is 404. The function <code>lend</code> has to tell these two cases apart, since the <code>UPDATE</code> changed zero rows in both. So it asks once more whether the book exists. This second query runs only when something was refused, and the good way stays short.</p>
<h3>A search with parts that may be missing</h3>
<p>The list accepts two filters, and each may be absent. Four combinations would need four fixed queries, and with five filters it would be 32. For this there is the <code>QueryBuilder</code>. With <code>push</code> you add a piece of text and with <code>push_bind</code> a value. The builder writes the placeholder number itself. The text begins with <code>WHERE true</code>, so that each further condition can start with <code>AND</code>.</p>
<p>In the run, <code>free=true</code> gives only <i>Emma</i>, since <i>Dune</i> is lent. The search for UN finds <i>Dune</i>, because <code>ILIKE</code> does not care about upper and lower case. And the last search contains the trick from the first lesson, a title that ends with OR and a condition that is always true. The answer is an empty list. The text went through <code>push_bind</code>, so it was looked up as a very odd title.</p>
<p>The price of the builder is that the compiler no longer checks the query. Keep it for the few places that need it, write a test for each filter, and never give a text from outside to <code>push</code>. If the visitor may choose the order of the list, compare his word with a fixed list in Rust and push your own text for it.</p>
<p>There is a detail in the last line of the search: <code>LIMIT 50</code>. A list without a limit works well with twenty books. With two million it fills the memory of the service, and one request is enough to bring it down.</p>
<h3>Twenty people at the same moment</h3>
<p>The burst at the end sends 20 requests for <i>Emma</i> together. There are two copies. Exactly 2 answers are 201 and 18 are 409. The table below it shows the state of the database afterwards. Both books have 0 copies, with one and two loans. Copies and loans together give the number we started with, so nothing was lost and nothing was lent twice. This last look is a good habit. An answer tells you what the service believes, and the database tells you what is true.</p>
<h3>What it costs</h3>
<p>Each request now makes one to four trips to the database. On the same machine a trip takes well under a millisecond. Across a data centre it is about half a millisecond to a millisecond, and between continents a hundred times more. So the number of trips per request matters more than the speed of your Rust code. The typical mistake is a loop: read 50 books, and then for each book ask for its loans. This makes 51 trips and is known as the <b>N plus 1 problem</b>. One query with a join, or one with a list of ids, does the same in one trip.</p>
<p>Some people expect the service to be faster now that it is in Rust. For most services the time is spent waiting for the database, and the language changes little. What you get from Rust is that a thousand requests can wait at the same time at almost no cost.</p>
<p>Restart the program now and ask for the books. They are still there. The library remembers.</p>
''',
 service=serve('service', F(SVC_MAIN, **{'src/error.rs': SVC_ERR, 'src/store.rs': SVC_STORE}), [
  {'m': 'POST', 'path': '/books', 'json': {'title': 'Dune', 'copies': 1}},
  {'m': 'POST', 'path': '/books', 'json': {'title': 'Emma', 'copies': 2}},
  {'m': 'POST', 'path': '/books', 'json': {'title': 'Dune', 'copies': 5}, 'note': 'The title exists. UNIQUE says no.'},
  {'m': 'POST', 'path': '/books', 'json': {'title': 'Ulysses', 'copies': -1}, 'note': 'CHECK says no.'},
  {'m': 'POST', 'path': '/books/1/loans', 'json': {'member': 'asha', 'days': 14}},
  {'m': 'POST', 'path': '/books/1/loans', 'json': {'member': 'ravi', 'days': 14}, 'note': 'The only copy is gone.'},
  {'m': 'POST', 'path': '/books/9/loans', 'json': {'member': 'ravi', 'days': 14}},
  {'path': '/books?free=true'}, {'path': '/books?title=UN'}, {'path': "/books?title=x'%20OR%20'a'='a", 'note': 'The strange title from the first lesson.'},
  {'burst': 20, 'm': 'POST', 'path': '/books/2/loans', 'json': {'member': 'crowd', 'days': 7}, 'time': False},
  {'sql': 'SELECT b.title, b.copies, count(l.id) AS loans FROM books b LEFT JOIN loans l ON l.book_id = b.id GROUP BY b.id ORDER BY b.id'},
 ], pg=True, only=['src/error.rs', 'src/store.rs', 'src/main.rs'], notes={
   'src/error.rs': {'sqlx::Error::RowNotFound =>': 'fetch_one found nothing.', 'PoolTimedOut': 'No free connection in time. The client may try again.', 'is_unique_violation': 'PostgreSQL reports a code, here 23505. sqlx gives it a name.', 'tracing::error!': 'Only the log learns what really happened.'},
   'src/store.rs': {'sqlx::FromRow': 'Needed for queries without a macro, such as the search.', '.push_bind(': 'The value travels apart from the text.', 'WHERE id = $1 AND copies > 0", book)': 'Look and subtract in one step.', 'if taken.rows_affected() == 0': 'Unknown book or no copy left. The next line tells which.', 'to_char(due - current_date': 'Written this way so that the page shows the same answer every day.', 'tx.commit().await?;': 'From here on both changes count.'},
   'src/main.rs': {'async fn lend(': 'The handler checks the form and leaves the rest to the store.', '.with_state(db)': 'The pool is the state. A clone of it is only a pointer.', 'sqlx::migrate!().run(&db)': 'Tables first, then the port opens.'}}, title='The library with PostgreSQL')),
 kw=['store module', 'AppError', 'is_unique_violation', 'is_check_violation', '409', '422', '503', 'QueryBuilder', 'push_bind', 'ILIKE', 'LIMIT', 'N plus 1'])

K.lesson('levels', 'Practice: a register that survives', fill('''
<p>The ladder repeats the chapter at four depths, and the lab lets you build it on your own machine. Three smaller tasks with tests are in the Assignments tab. They run in the browser on the Rust Playground, without a database.</p>
[[ladder]]
[[grow]]
[[lab]]
<h3>Two larger assignments</h3>
<p><b>Medium.</b> Add the way back: <code>POST /loans/{id}/return</code> deletes the loan and puts the copy back, both or none. When two requests return the same loan at the same moment, only one may succeed. A hint: <code>DELETE FROM loans WHERE id = $1 RETURNING book_id</code> gives you a row only once.</p>
<p><b>Hard.</b> A member may have at most three loans. The rule must hold when ten requests of the same member arrive together. Counting first and inserting then is a race. Make a table <code>members</code>, lock the row of the member with <code>FOR UPDATE</code>, then count and insert. Prove it with <code>xargs -P 10</code>, and look at the table afterwards.</p>
''', ladder=ladder('<p>The database keeps the data. The pool lends connections. The text of a query is fixed and values travel as <code>$1</code>.</p>',
        '<p>Checked macros for fixed queries, migrations as files, <code>.sqlx</code> for the build machine, one place that turns database errors into 404, 409 and 422.</p>',
        '<p>Transactions with rollback on drop, one statement or <code>FOR UPDATE</code> against races, short loans from the pool, expand and contract for tables in use.</p>',
        '<p>Count trips to the database, choose isolation levels, repeat on 40001, build indexes without locking writers, and practise the return of a backup.</p>'),
 grow=grow('One pool and bound values.', 'Checked queries, migrations, transactions.', 'Races, changes under load, limits of the pool.'),
 lab=lab('the library on PostgreSQL', '<ol><li>Install PostgreSQL and sqlx-cli with the steps of the first lesson, and create the database <code>library</code>.</li><li>Download the project of the last lesson, unpack it, run <code>sqlx migrate run</code> and then <code>cargo run</code>.</li><li>Send the requests of the page. Stop the program, start it again and list the books.</li><li>Misspell a column in <code>store.rs</code> and read the message of <code>cargo check</code>.</li><li>Run <code>cargo sqlx prepare</code>, stop PostgreSQL, and build with <code>SQLX_OFFLINE=true</code>.</li><li>Open two windows with <code>psql</code>. Type <code>BEGIN; SELECT copies FROM books WHERE id = 1 FOR UPDATE;</code> in both. The second one waits. Type <code>COMMIT;</code> in the first and watch the second go on.</li><li>Add the column <code>language</code> in three steps, and keep the old program running until the last.</li></ol>')),
 kw=['beginner', 'expert', 'lab', 'assignments', 'psql'])

K.lesson('recap', 'Chapter summary', fill('''
<p>The library has a register now. The compiler reads its queries, the tables change through numbered files, and the last copy goes to exactly one person. But the service still believes everybody. Whoever writes "asha" into the form borrows books as Asha.</p>
[[recap]]
[[files]]
''', recap=recap([
    '<b>Values</b> travel apart from the text, as <code>$1</code> with <code>bind</code>. SQL made with <code>format!</code> does not compile.',
    '<b>The pool</b> is small and shared. <code>PoolTimedOut</code> means that all connections were in use, so look for long loans.',
    '<b>query!, query_as!, query_scalar!</b> ask the database while compiling. A calculated column is an <code>Option</code> until you promise otherwise.',
    '<b>Migrations</b> are files that never change once they ran. In use, expand first and contract last.',
    '<b>Transactions</b> need a <code>commit</code>. Every other way out undoes all changes.',
    '<b>Races</b>: never read, decide in Rust and write back. Use one statement, or <code>FOR UPDATE</code>, or a rule in the table.'],
    'Members get a password, a login and a way to stay logged in.'),
 files=files('Three tasks without crates: find the migrations that are missing, translate a database error, and lend a book so that all or nothing happens.')),
 kw=['summary', 'recap'])

K.quiz('e', 'What does a connection pool do?', ['It keeps a few connections open and lends them to queries', 'It opens a new connection for each request', 'It stores the results of queries', 'It copies the database to a second server'], 0, 'Three boats, twelve people.', 'Opening a connection is slow and the database allows only a limited number. The pool does not remember any results, that would be a cache.')
K.quiz('e', 'Why does the title with an apostrophe break the glued query?', ['The apostrophe ends the text in SQL', 'PostgreSQL does not allow apostrophes in data', 'The title is too long', 'format! removes the apostrophe'], 0, 'Where does the text end for the database?', 'Apostrophes are allowed in the data. Sent with bind, the same title is found or not found without any error. Only in the text of the query it has a meaning.')
K.quiz('e', 'What does tx.commit() do?', ['It makes all changes of the transaction count together', 'It undoes the changes', 'It returns the connection without saving', 'It runs the migrations'], 0, 'One instant for all.', 'Without it, tx is dropped at the end of the function and everything is taken back, without an error message.')
K.quiz('e', 'When does query_as! find a misspelled column?', ['While the program compiles', 'When the first request arrives', 'When the program starts', 'Never, you need a test'], 0, 'The tailor measures first.', 'The macro sends the text to the database during the build. The function query_as without the exclamation mark finds it only when the line runs.')
K.quiz('m', 'A migration that already ran contains a mistake. What do you do?', ['Add a new migration that repairs it', 'Edit the file', 'Delete the table _sqlx_migrations', 'Rename the file'], 0, 'The page of 1991.', 'sqlx stores a checksum for each applied file and refuses an edited one. Even without the check, databases that already ran the file would never get your change.')
K.quiz('m', 'Why is count(*) an Option in query!?', ['PostgreSQL does not promise that a calculated column is never null', 'A count can be negative', 'The table may be missing', 'i64 is too small for it'], 0, 'What does the database promise?', 'A plain column has NOT NULL in the table, a calculation has nothing. You know that a count always has a value, so you write AS "n!" and get an i64.')
K.quiz('m', 'The log says PoolTimedOut, and the database is almost idle. What is the likely cause?', ['Handlers keep connections while they wait for something else', 'The database is too slow', 'The password is wrong', 'The table has no index'], 0, 'Who has the boats?', 'The error only says that all connections of this program were lent for the whole waiting time. An idle database and an empty pool together mean long transactions or a forgotten connection.')
K.quiz('m', 'An insert inside a transaction fails and the question mark leaves the function. What happens to the update before it?', ['It is rolled back, because tx is dropped', 'It stays', 'It is committed later', 'It stays locked until the restart'], 0, 'No commit was reached.', 'Dropping a Transaction without a commit is a rollback in sqlx. That holds for each way out, also for a panic or a time limit.')
K.quiz('h', 'Two requests read copies = 1 in their own transactions, and both write 0. Which statement is right?', ['Both transactions succeed, and the last copy is lent twice', 'The second transaction fails by itself', 'The CHECK on copies stops the second one', 'The pool lets only one of them run'], 0, 'Read committed.', 'The value 0 is allowed, so the CHECK sees nothing wrong. PostgreSQL only compares what each statement does, not what your Rust code had read before.')
K.quiz('h', 'A required column is added while the old release still runs. Which order works?', ['Add it empty, switch to the new release, fill, then demand NOT NULL', 'Add it with NOT NULL, then switch', 'Fill, demand NOT NULL, then switch', 'Switch first, then add the column'], 0, 'When is the last old insert over?', 'As long as the old release writes rows without the column, the rule either cannot be set or breaks its inserts. And the new release cannot write a column that does not exist yet.')
K.quiz('h', 'Inside a transaction one query uses the pool by mistake instead of tx. What happens?', ['It runs on another connection, and it stays even if the transaction is rolled back', 'It does not compile', 'It is part of the transaction all the same', 'The transaction ends at once'], 0, 'Which line does it travel on?', 'The type of the pool is accepted everywhere, so the compiler is silent. A function that takes a PgConnection instead of the pool cannot make this mistake.')
K.quiz('x', 'Interview: how do you make sure that the last copy is lent only once, with several copies of the service running?', ['One UPDATE with copies > 0 in its condition, then check the number of changed rows', 'A Mutex around the handler', 'Read the number twice before writing', 'A pool with one connection in each copy'], 0, 'Where do all requests meet?', 'A Mutex and a pool of one protect a single process. Reading twice makes the gap smaller and does not close it. Only the database sees all requests.')
spread(K)

K.calc('e', '12 handlers want one query each. The pool has 4 connections and a query takes 100 ms. After how many ms is the last one done?', '300', 'Count the rounds.', ['12 / 4 = 3 rounds.', 'Each takes 100 ms.', eq('3 × 100 = 300 ms')], check=300)
K.calc('e', 'A book had 5 copies. 3 loans were committed and 2 more were rolled back. How many copies are on the shelf?', '2', 'Only commits count.', ['A rollback puts its copy back, so 2 of the 5 loans change nothing.', '3 loans were committed.', eq('5 − 3 = 2')], check=2)
K.calc('m', 'A query takes 5 ms and the pool has 10 connections. How many queries per second are possible at most?', '2000', 'One connection first.', ['One query takes 5 ms.', 'One connection manages 1000 / 5 = 200.', eq('200 × 10 = 2000')], check=2000)
K.calc('m', 'PostgreSQL allows 100 connections, and 10 are kept for tools. 6 copies of the service share the rest equally. What is the largest max_connections?', '15', 'Divide what is left.', ['Take away the 10 for the tools: 100 − 10 = 90.', 'All copies get the same share.', eq('90 / 6 = 15')], check=15)
K.calc('h', 'A transaction holds the lock on one book for 40 ms. How many loans of this book are possible per second?', '25', 'One after the other.', ['The lock lets one pass at a time.', 'A second has 1000 ms.', eq('1000 / 40 = 25')], check=25)
K.calc('h', 'A page shows 50 books and asks for the loans of each book on its own. One trip takes 2 ms. How many ms does one query with a join save?', '100', 'Count the trips.', ['There are 1 + 50 = 51 trips.', '51 × 2 = 102 ms.', 'One query with a join is one trip of 2 ms.', eq('102 − 2 = 100 ms')], check=100)

K.assign('nextmig', 'e', 'The next migration',
         '<p>Migration files start with a number and an underscore, like <code>20261201000000_create_books.sql</code>. Write <code>pending(files: &amp;[&amp;str], applied: &amp;[i64]) -&gt; Vec&lt;i64&gt;</code> that returns the versions in files that are not in applied, smallest first, as migrate!() would run them.</p>',
         '''
fn pending(files: &[&str], applied: &[i64]) -> Vec<i64> {
    todo!()
}
''', [('pending(&["2_b.sql", "1_a.sql", "3_c.sql"], &[1])', '[2, 3]'), ('pending(&["1_a.sql"], &[1])', '[]'), ('pending(&["20261202000000_loans.sql", "20261201000000_books.sql"], &[])', '[20261201000000, 20261202000000]')],
         '''
fn pending(files: &[&str], applied: &[i64]) -> Vec<i64> {
    let mut v: Vec<i64> = files
        .iter()
        .filter_map(|f| f.split('_').next()?.parse().ok())
        .filter(|n| !applied.contains(n))
        .collect();
    v.sort();
    v
}
''', 'split on _, parse the first piece, filter out applied ones, then sort.', '<p>Timestamps as versions keep two developers from picking the same number on the same day.</p>')
K.assign('dberr', 'm', 'Database error to status',
         '<p>Postgres reports errors with a five letter SQLSTATE code. Write <code>status(code: Option&lt;&amp;str&gt;, no_row: bool) -&gt; u16</code>: no_row gives 404, <code>"23505"</code> (unique violation) gives 409, <code>"23514"</code> (check violation) gives 422, <code>"23503"</code> (foreign key violation) gives 422, any other code or None gives 500.</p>',
         '''
fn status(code: Option<&str>, no_row: bool) -> u16 {
    todo!()
}
''', [('status(None, true)', '404'), ('status(Some("23505"), false)', '409'), ('status(Some("23514"), false)', '422'), ('status(Some("23503"), false)', '422'), ('status(Some("40001"), false)', '500'), ('status(None, false)', '500')],
         '''
fn status(code: Option<&str>, no_row: bool) -> u16 {
    if no_row {
        return 404;
    }
    match code {
        Some("23505") => 409,
        Some("23514") | Some("23503") => 422,
        _ => 500,
    }
}
''', 'Check no_row first, then match on the Option with string patterns.', '<p>is_unique_violation and is_check_violation in sqlx look at exactly these codes. 40001 is a serialization failure, which a careful app retries.</p>')
K.assign('allornothing', 'h', 'All or nothing',
         '<p>Model a borrow. Write <code>borrow(copies: i32, loans: i32, fail_at: u8) -&gt; (i32, i32, u16)</code> returning the committed (copies, loans, status). If copies is 0 return status 409. fail_at 1 means a crash after the UPDATE, 2 means the INSERT fails: both give 500. Otherwise take one copy, add one loan, 200. A failure must leave copies and loans as they were.</p>',
         '''
fn borrow(copies: i32, loans: i32, fail_at: u8) -> (i32, i32, u16) {
    todo!()
}
''', [('borrow(2, 0, 0)', '(1, 1, 200)'), ('borrow(2, 0, 1)', '(2, 0, 500)'), ('borrow(1, 3, 2)', '(1, 3, 500)'), ('borrow(0, 5, 0)', '(0, 5, 409)')],
         '''
fn borrow(copies: i32, loans: i32, fail_at: u8) -> (i32, i32, u16) {
    if copies == 0 {
        return (copies, loans, 409);
    }
    let (mut c, mut l) = (copies, loans);   // the transaction's private view
    c -= 1;
    if fail_at == 1 {
        return (copies, loans, 500);        // rollback: return the committed values
    }
    if fail_at == 2 {
        return (copies, loans, 500);
    }
    l += 1;
    (c, l, 200)                               // commit
}
''', 'Work on copies of the numbers, and return the originals on every failure path.', '<p>This is exactly what a transaction gives you: a private copy that becomes real only at commit.</p>')

K.must('Values', 'SQL text is fixed, values travel as $1 with bind or a macro. sqlx refuses text made with format!, AssertSqlSafe is the exception.')
K.must('Pool', 'One PgPool in the state. max_connections times copies below the server limit, acquire_timeout of 2 or 3 seconds, 503 when it is empty.')
K.must('Checked queries', 'query!, query_as!, query_scalar! ask the database while compiling. AS "x!" promises not null. cargo sqlx prepare for builds without one.')
K.must('Migrations', 'Files that never change once they ran. Expand, switch, fill, contract. CREATE INDEX CONCURRENTLY needs a no-transaction file.')
K.must('Transactions', 'begin, all writes on &mut *tx, commit. Dropping tx rolls back. Nothing slow inside.')
K.must('Races', 'One UPDATE with the condition and rows_affected, or FOR UPDATE, or UNIQUE. Never read, decide in Rust, write back.')

T = K.topic(
    slug='rs-axum-data', topic='rs-axum-data', step=(1, 'Build the service', 'rs-ax1', 'One library service: requests, a real database and logins.', 'Advanced'),
    title='sqlx with PostgreSQL: checked queries, migrations and transactions', short='sqlx and Postgres', badge='A.2', minutes=100,
    lead='The library gets a register that survives a restart. Send values safely, share a few connections between many requests, let the compiler read your SQL, change tables while people use them, and lend the last copy to exactly one person. All programs ran against a real PostgreSQL.',
    desc='sqlx 0.9.1, PostgreSQL 16, PgPool, PgPoolOptions, PoolTimedOut, query!, query_as!, query_scalar!, compile time checked SQL, nullability override, .sqlx offline, cargo sqlx prepare, SQLX_OFFLINE, migrate!, _sqlx_migrations, sqlx-cli, expand and contract, QueryBuilder, push_bind, SQL injection, SqlSafeStr, AssertSqlSafe, unique violation 409, transaction, begin, commit, rollback, race condition, FOR UPDATE, isolation, GitLab 2017',
    summary='A pool, checked queries, migrations, transactions and races, on a running service.',
    keywords=['sqlx', 'Postgres', 'query!', 'migrations', 'transactions', 'race condition', 'offline'],
    recap='<p>Fixed text and bound values, a small pool, queries that the compiler checks, tables that change through files, and one statement for the last copy.</p>',
    added='2026-12-25')
