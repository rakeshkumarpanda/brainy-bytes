# Axum in production A.2: sqlx 0.9.1 with Postgres 16 behind an Axum service. Follows the sqlx 0.9.1 sources and
# CHANGELOG (query!, query_as!, query_scalar! checked against DATABASE_URL while compiling; the offline data in .sqlx
# written when SQLX_OFFLINE_DIR is set, which is what cargo sqlx prepare does, and read with SQLX_OFFLINE=true;
# sqlx::migrate!() embedding ./migrations and recording them in _sqlx_migrations; PgPoolOptions; Transaction rolled
# back on drop; column overrides like "n!"; DatabaseError::is_unique_violation and is_check_violation; QueryBuilder
# with push_bind; and the 0.9.0 change #3723 that makes query() take impl SqlSafeStr, only &'static str or
# AssertSqlSafe, as a speed bump against format! SQL). Postgres docs: SELECT ... FOR UPDATE row locks and the
# default READ COMMITTED isolation. Story: GitLab, Postmortem of database outage of January 31 (10 Feb 2017):
# about 300 GB deleted from the primary by mistake, about 18 hours down, data from about 6 hours lost, and the
# pg_dump backups had been failing unnoticed because the tool version did not match the 9.6 server.
# Every program is a real Cargo project compiled with rustc 1.100.1 against Postgres 16, started and sent real
# requests at build time by axumkit.py. The outputs are those real runs.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, files, talk, compiler, show, term, setup, lab, stack, local, see, ossteps
from axumkit import req

chapter('rs-axum-data')
K = RKit()
DB = {'axum': '0.8.9', 'tokio': '{ version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }',
      'serde': '{ version = "1", features = ["derive"] }', 'serde_json': '1',
      'sqlx': '{ version = "0.9.1", default-features = false, features = ["runtime-tokio", "postgres", "macros", "migrate"] }'}
BOOKS = "CREATE TABLE books (\n    id BIGSERIAL PRIMARY KEY,\n    title TEXT NOT NULL UNIQUE,\n    copies INT NOT NULL CHECK (copies >= 0)\n);"
LOANS = "CREATE TABLE loans (\n    id BIGSERIAL PRIMARY KEY,\n    member TEXT NOT NULL,\n    book_id BIGINT NOT NULL REFERENCES books (id)\n);"
SERVE = r'''
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await?;
    println!("listening on {}", listener.local_addr()?);
    axum::serve(listener, app).await?;
    Ok(())'''

K.code('books', r'''
use axum::{
    extract::{Path, Query, State},
    http::StatusCode,
    response::{IntoResponse, Response},
    routing::get,
    Json, Router,
};
use serde::{Deserialize, Serialize};
use serde_json::json;
use sqlx::{postgres::PgPoolOptions, PgPool, Postgres, QueryBuilder};

#[derive(Serialize, sqlx::FromRow)]
struct Book {
    id: i64,
    title: String,
    copies: i32,
}

#[derive(Deserialize)]
struct NewBook {
    title: String,
    copies: i32,
}

#[derive(Deserialize)]
struct Filter {
    title: Option<String>,
    min_copies: Option<i32>,
}

// database errors become clear answers, the details stay in the log
struct DbError(sqlx::Error);

impl From<sqlx::Error> for DbError {
    fn from(e: sqlx::Error) -> Self {
        DbError(e)
    }
}

impl IntoResponse for DbError {
    fn into_response(self) -> Response {
        let (status, msg) = match &self.0 {
            sqlx::Error::RowNotFound => (StatusCode::NOT_FOUND, "no such book"),
            sqlx::Error::Database(d) if d.is_unique_violation() => (StatusCode::CONFLICT, "that title already exists"),
            sqlx::Error::Database(d) if d.is_check_violation() => (StatusCode::UNPROCESSABLE_ENTITY, "copies cannot be negative"),
            e => {
                eprintln!("database error: {e}");
                (StatusCode::INTERNAL_SERVER_ERROR, "internal error")
            }
        };
        (status, Json(json!({ "error": msg }))).into_response()
    }
}

async fn add(State(db): State<PgPool>, Json(b): Json<NewBook>) -> Result<(StatusCode, Json<Book>), DbError> {
    let book = sqlx::query_as!(
        Book,
        "INSERT INTO books (title, copies) VALUES ($1, $2) RETURNING id, title, copies",
        b.title,
        b.copies
    )
    .fetch_one(&db)
    .await?;
    Ok((StatusCode::CREATED, Json(book)))
}

async fn one(State(db): State<PgPool>, Path(id): Path<i64>) -> Result<Json<Book>, DbError> {
    let book = sqlx::query_as!(Book, "SELECT id, title, copies FROM books WHERE id = $1", id)
        .fetch_one(&db)            // no row gives sqlx::Error::RowNotFound, which becomes 404
        .await?;
    Ok(Json(book))
}

// filters that may or may not be there: build the SQL with QueryBuilder, values always bound
async fn search(State(db): State<PgPool>, Query(f): Query<Filter>) -> Result<Json<Vec<Book>>, DbError> {
    let mut q: QueryBuilder<Postgres> = QueryBuilder::new("SELECT id, title, copies FROM books WHERE true");
    if let Some(t) = f.title {
        q.push(" AND title ILIKE ").push_bind(format!("%{t}%"));
    }
    if let Some(m) = f.min_copies {
        q.push(" AND copies >= ").push_bind(m);
    }
    q.push(" ORDER BY id");
    let books = q.build_query_as::<Book>().fetch_all(&db).await?;
    Ok(Json(books))
}

async fn stats(State(db): State<PgPool>) -> Result<String, DbError> {
    let r = sqlx::query!(r#"SELECT count(*) AS "books!", sum(copies) AS "copies" FROM books"#).fetch_one(&db).await?;
    Ok(format!("{} books, copies: {:?}\n", r.books, r.copies))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let db = PgPoolOptions::new().max_connections(5).connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;                  // the files in ./migrations, compiled into the program
    // _sqlx_migrations is made by sqlx itself, so this read is not a checked macro
    let done: Vec<(i64, String)> = sqlx::query_as("SELECT version, description FROM _sqlx_migrations ORDER BY version")
        .fetch_all(&db).await?;
    for (version, description) in done {
        println!("applied migration {version} {description}");
    }
    let app = Router::new()
        .route("/books", get(search).post(add))
        .route("/books/{id}", get(one))
        .route("/stats", get(stats))
        .with_state(db);''' + SERVE + r'''
}
''', deps=DB, app={'db': True, 'offline': True, 'show_sqlx': True,
                   'migrations': {'20261201000000_create_books.sql': BOOKS,
                                  '20261202000000_seed_books.sql': "INSERT INTO books (title, copies) VALUES ('The Rust Book', 3), ('Rust for Rustaceans', 1);"},
                   'requests': [
    req('GET', '/stats'),
    req('POST', '/books', json_body={'title': 'Zero to Production', 'copies': 2}),
    req('POST', '/books', json_body={'title': 'The Rust Book', 'copies': 1}),
    req('POST', '/books', json_body={'title': 'Minus One', 'copies': -1}),
    req('GET', '/books/2'),
    req('GET', '/books/99'),
    req('GET', '/books?title=rust'),
    req('GET', '/books?min_copies=2'),
    req('GET', "/books?title=x%27%20OR%20%271%27=%271", note="an attacker types  x' OR '1'='1  as the title"),
    req('GET', '/stats'),
]})

K.code('typo', r'''
use sqlx::PgPool;

async fn titles(db: &PgPool) -> Result<Vec<String>, sqlx::Error> {
    sqlx::query_scalar!("SELECT titel FROM books ORDER BY id").fetch_all(db).await
}

async fn add(db: &PgPool) -> Result<(), sqlx::Error> {
    sqlx::query!("INSERT INTO books (title, copies) VALUES ($1, $2)", "Dune", "three").execute(db).await?;
    Ok(())
}

#[tokio::main]
async fn main() {
    let db = PgPool::connect(&std::env::var("DATABASE_URL").unwrap()).await.unwrap();
    add(&db).await.unwrap();
    println!("{:?}", titles(&db).await);
}
''', deps=DB, fail=True, app={'db': True, 'run': False, 'migrations': {'20261201000000_create_books.sql': BOOKS}})

K.code('glue', r'''
use sqlx::PgPool;

async fn find(db: &PgPool, name: &str) -> Result<i64, sqlx::Error> {
    let sql = format!("SELECT count(*) FROM members WHERE name = '{name}'");
    sqlx::query_scalar(&sql).fetch_one(db).await
}

#[tokio::main]
async fn main() {
    let db = PgPool::connect(&std::env::var("DATABASE_URL").unwrap()).await.unwrap();
    println!("{:?}", find(&db, "x' OR '1'='1").await);
}
''', deps=DB, fail=True, app={'run': False})

K.code('tx', r'''
use axum::{extract::State, http::StatusCode, routing::{get, post}, Json, Router};
use serde::Deserialize;
use serde_json::{json, Value};
use sqlx::{postgres::PgPoolOptions, PgPool};

#[derive(Deserialize)]
struct Borrow {
    member: String,
    book_id: i64,
    fail_after_update: Option<bool>,   // only for the lesson: pretend the server breaks half way
}

type ApiError = (StatusCode, Json<Value>);

fn err(status: StatusCode, msg: &str) -> ApiError {
    (status, Json(json!({ "error": msg })))
}

async fn borrow(State(db): State<PgPool>, Json(b): Json<Borrow>) -> Result<Json<Value>, ApiError> {
    let five_hundred = |e: sqlx::Error| { eprintln!("db error: {e}"); err(StatusCode::INTERNAL_SERVER_ERROR, "database error") };
    let mut tx = db.begin().await.map_err(five_hundred)?;                       // BEGIN

    // lock the row, so two people cannot take the last copy at the same moment
    let copies = sqlx::query_scalar!("SELECT copies FROM books WHERE id = $1 FOR UPDATE", b.book_id)
        .fetch_optional(&mut *tx).await.map_err(five_hundred)?
        .ok_or_else(|| err(StatusCode::NOT_FOUND, "no such book"))?;            // early return: tx dropped, ROLLBACK
    if copies == 0 {
        return Err(err(StatusCode::CONFLICT, "no copies left"));               // ROLLBACK
    }
    sqlx::query!("UPDATE books SET copies = copies - 1 WHERE id = $1", b.book_id)
        .execute(&mut *tx).await.map_err(five_hundred)?;
    if b.fail_after_update == Some(true) {
        return Err(err(StatusCode::INTERNAL_SERVER_ERROR, "crashed half way"));  // ROLLBACK undoes the UPDATE
    }
    let loan = sqlx::query_scalar!("INSERT INTO loans (member, book_id) VALUES ($1, $2) RETURNING id", b.member, b.book_id)
        .fetch_one(&mut *tx).await.map_err(five_hundred)?;
    tx.commit().await.map_err(five_hundred)?;                                    // COMMIT: both rows or neither
    Ok(Json(json!({ "loan": loan, "copies_left": copies - 1 })))
}

async fn report(State(db): State<PgPool>) -> String {
    let r = sqlx::query!(r#"SELECT (SELECT copies FROM books WHERE id = 1) AS "copies!", (SELECT count(*) FROM loans) AS "loans!""#)
        .fetch_one(&db).await.unwrap();
    format!("copies on the shelf: {}, loans: {}\n", r.copies, r.loans)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let db = PgPoolOptions::new().max_connections(5).connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!().run(&db).await?;
    sqlx::query!("INSERT INTO books (title, copies) VALUES ('The Rust Book', 2)").execute(&db).await?;
    let app = Router::new().route("/borrow", post(borrow)).route("/report", get(report)).with_state(db);''' + SERVE + r'''
}
''', deps=DB, app={'db': True, 'migrations': {'20261201000000_create_books.sql': BOOKS, '20261202000000_create_loans.sql': LOANS}, 'requests': [
    req('GET', '/report'),
    req('POST', '/borrow', json_body={'member': 'asha', 'book_id': 1}),
    req('POST', '/borrow', json_body={'member': 'ravi', 'book_id': 1, 'fail_after_update': True}),
    req('GET', '/report'),
    req('POST', '/borrow', json_body={'member': 'ravi', 'book_id': 1}),
    req('POST', '/borrow', json_body={'member': 'meera', 'book_id': 1}),
    req('POST', '/borrow', json_body={'member': 'meera', 'book_id': 7}),
    req('GET', '/report'),
]})

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'A real database behind the API', f'''
{talk('A library keeps its books on shelves, not in the librarian’s head. If the librarian goes home, the books are still there in the morning. Your service is the librarian and Postgres is the shelves. sqlx is the Rust library that talks to Postgres without blocking Tokio, and it has a trick no other popular library has: while your program compiles, it asks a real Postgres whether every query is correct. In this chapter the server, the database and the requests are all real.')}
{see('rust', 'rs-db', 'SQL from Rust, the basics', 'rusqlite, parameters, a first sqlx query and ACID are taught there. This chapter goes on with Postgres in a running Axum service.')}
{see('sql', 'sql-transactions', 'Transactions in depth', 'Isolation levels, locks and anomalies are explained in the SQL subject.')}
{wwh('<p>A pool of Postgres connections shared by every handler, queries checked by the compiler, table changes kept as numbered migration files, and transactions for changes that must happen together.</p>',
     '<p>Data must outlive the process. Many requests run at once, so they need shared, safe access. A typo in SQL should break the build, not a customer’s request.</p>',
     '<p>PgPoolOptions opens a few connections and lends one to each query. query! sends your SQL to Postgres while compiling to learn its columns and types. migrate!() runs new migration files at start up. db.begin() starts a transaction that rolls back unless you commit.</p>')}
{ossteps('Install Postgres 16 and sqlx-cli',
    '<ol><li>Install Homebrew from brew.sh, then <code>brew install postgresql@16</code> and <code>brew services start postgresql@16</code>.</li><li><code>createdb library</code> makes a database.</li><li><code>cargo install sqlx-cli --no-default-features --features postgres,rustls</code> gives you the <code>sqlx</code> command.</li><li>Put <code>DATABASE_URL=postgres://localhost/library</code> in a <code>.env</code> file in the project.</li></ol>',
    '<ol><li>Download the Postgres 16 installer for Windows from postgresql.org and run it. Remember the password you give the postgres user.</li><li>Open SQL Shell (psql) and run <code>CREATE DATABASE library;</code>.</li><li><code>cargo install sqlx-cli --no-default-features --features postgres,rustls</code>.</li><li>In <code>.env</code>: <code>DATABASE_URL=postgres://postgres:YOURPASSWORD@localhost/library</code>.</li></ol>',
    '<ol><li>Ubuntu or Debian: <code>sudo apt install postgresql</code> (Ubuntu 24.04 ships 16). Fedora: <code>sudo dnf install postgresql-server</code> then <code>sudo postgresql-setup --initdb</code>.</li><li><code>sudo -u postgres createuser --superuser $USER</code> and <code>createdb library</code>.</li><li><code>cargo install sqlx-cli --no-default-features --features postgres,rustls</code>.</li><li>In <code>.env</code>: <code>DATABASE_URL=postgres:///library</code>.</li></ol>',
    '<ol><li>In the Linux development environment, follow the Debian steps.</li></ol>')}
{show('Cargo.toml', '[dependencies]\naxum = "0.8.9"\ntokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }\nserde = { version = "1", features = ["derive"] }\nserde_json = "1"\nsqlx = { version = "0.9.1", default-features = false, features = ["runtime-tokio", "postgres", "macros", "migrate"] }',
      {5: 'Turn the defaults off and pick exactly what you use: the Tokio runtime, the Postgres driver, the query macros and migrations. Add "tls-rustls" when your database needs TLS, as most cloud databases do.'}, 'toml')}
''', kw=['sqlx', 'Postgres', 'PgPool', 'pool', 'sqlx-cli', 'DATABASE_URL', 'setup'])

K.lesson('checked', 'Queries the compiler checks', f'''
{talk('With query, query_as and query_scalar written as macros, with an exclamation mark, sqlx sends your SQL to the database named in DATABASE_URL while the program compiles. Postgres answers with the column names, their types and which ones can be null, and sqlx turns that into Rust types. If a column name is wrong, or you pass text where Postgres wants a number, the build fails with a clear message. The macros only check, they do not change your SQL, and the values are always sent separately as parameters, so they are safe from SQL injection.')}
{local('typo', 'It is meant to fail. It needs Postgres with the books table, because the check happens while compiling.')}
{compiler('Two mistakes, two errors, both before the program ever ran. The first comes from Postgres itself: column titel does not exist. The odd at line 3729 is a line in Postgres’s own source code, not in yours. The second is a plain Rust type error: copies is INT in the table, so the macro made that parameter an i32, and "three" is a &str.')}
{table(['Macro', 'Gives you', 'Use it for'], [
    ['<code>query!</code>', 'an anonymous struct with one field per column', 'quick reads and writes'],
    ['<code>query_as!(Book, ...)</code>', 'your own struct, fields matched by name', 'rows you return as JSON'],
    ['<code>query_scalar!</code>', 'one value', 'count, an id from RETURNING'],
    ['<code>query()</code> without !', 'nothing checked, you bind and read by hand', 'SQL that is only known at run time'],
])}
{table(['Column override', 'Meaning', 'Example'], [
    ['<code>AS "n!"</code>', 'trust me, it is never null', '<code>count(*) AS "n!"</code> gives i64, not Option'],
    ['<code>AS "n?"</code>', 'it may be null', 'a LEFT JOIN column'],
    ['<code>AS "n: MyType"</code>', 'decode as this Rust type', 'a newtype around i64'],
])}
{note('Postgres cannot always prove an expression is never null. count(*) looks like it could be, so plain query! gives Option&lt;i64&gt;. The "books!" override in the next example makes it i64.', 'tip')}
''', kw=['query!', 'query_as!', 'query_scalar!', 'compile time checks', 'nullability', 'column override', 'type checking'])

K.lesson('migrate', 'Migrations and offline builds', f'''
{talk('A migration is a small numbered SQL file that changes the tables, like a page in the database’s diary. sqlx migrate add makes the next file, and sqlx::migrate! puts every file inside your program, so when it starts it runs the ones this database has not seen yet and writes each into a table called _sqlx_migrations. Never edit a migration that already ran somewhere: add a new one. And because the query macros need a database while compiling, sqlx can save what it learned into a .sqlx folder, so your CI server can build with no database at all.')}
{show('The sqlx-cli workflow', 'sqlx migrate add create_books      # makes migrations/<timestamp>_create_books.sql\nsqlx migrate run                   # applies new files to DATABASE_URL\ncargo sqlx prepare                 # writes .sqlx/query-<hash>.json for every checked query\ngit add migrations .sqlx           # both belong in version control\nSQLX_OFFLINE=true cargo build      # CI: builds from .sqlx with no database',
      {1: 'The file name starts with a timestamp, so files sort in the order they were made.', 3: 'Run it again whenever you change a query, or CI will fail with no cached data for this query.', 5: 'The build of this page does the same thing without the CLI: it compiles once with DATABASE_URL and SQLX_OFFLINE_DIR set, then again with SQLX_OFFLINE=true.'}, 'shell')}
{show('migrations/20261201000000_create_books.sql', BOOKS, {2: 'BIGSERIAL gives an i64 id that counts up by itself.', 3: 'UNIQUE is enforced by Postgres, even when two requests race.', 4: 'CHECK keeps bad data out, whatever the Rust code does.'}, 'sql')}
<p>The books program in the next lesson first shows the <code>.sqlx</code> folder that compiling against the database wrote, one JSON file per query, then the server built again with <code>SQLX_OFFLINE=true</code> and no database, then the server applying its migrations on an empty database at start up.</p>
''', kw=['migrations', 'migrate!', '_sqlx_migrations', 'sqlx migrate add', 'offline', '.sqlx', 'cargo sqlx prepare', 'SQLX_OFFLINE', 'CI'])

K.lesson('api', 'A books API on Postgres', f'''
{talk('Here is everything together: a pool in the state, the migrations run at start up, checked queries in the handlers, and one error type that turns database errors into honest answers. A duplicate title is the database saying unique violation, so the client gets 409. A negative number of copies breaks the CHECK, so 422. A missing row is 404. Everything else is logged and answered with a plain 500. Filters that may or may not be given use QueryBuilder, which adds SQL pieces but always sends the values as parameters.')}
{local('books', 'It needs Postgres and DATABASE_URL. Run sqlx migrate run first or let the program run its own migrations.')}
{steps('Read the run', [
    'The ls .sqlx and cat lines show the offline data. Each file has the query, its column types and nullability, and a hash of the SQL in its name. Commit this folder.',
    'At start up the program applied both migrations to an empty database and printed what _sqlx_migrations now records.',
    'The duplicate title and the negative copies were stopped by Postgres constraints, and DbError turned them into 409 and 422 instead of leaking the database message.',
    '<code>/books/99</code> made fetch_one return RowNotFound, which became 404.',
    'The attacker’s title came back as an empty list. It went to Postgres as a bound value inside ILIKE, so the quote was just a letter to search for.',
    '<code>sum(copies)</code> stayed an Option, Some(6), because a sum of no rows is null. The count used "books!" and is a plain number.'])}
<p>sqlx 0.9 also guards the unchecked <code>query()</code> function. It only accepts a <code>&amp;\'static str</code>, so SQL glued together with format! does not compile:</p>
{local('glue', 'It is meant to fail. Use a literal with $1 and bind, a checked macro, or QueryBuilder with push_bind.')}
{compiler('Read the first line: dynamic SQL strings should be audited for possible injections. This guard arrived in sqlx 0.9.0. The note offers AssertSqlSafe for the rare SQL that really must be built at run time, and the word Assert is there so a reviewer notices it. Ignore the help line that suggests &*sql: as the second note says, only &\'static str is accepted.')}
{note('Table and column names can never be parameters. If a user picks the sort column, match it against a fixed list in Rust and push only your own literal text.', 'warn')}
''', kw=['books API', 'DbError', 'is_unique_violation', 'is_check_violation', 'RowNotFound', '409', 'QueryBuilder', 'push_bind', 'SqlSafeStr', 'AssertSqlSafe', 'SQL injection'])

K.lesson('tx', 'Transactions: all or nothing', f'''
{talk('Borrowing a book takes two writes: one copy off the shelf, one new loan. They must both happen or neither. db.begin starts a transaction, every query inside uses the transaction instead of the pool, and tx.commit saves both together. If the handler returns early, with a question mark or an error, the transaction is dropped without commit and sqlx rolls it back. Rust’s ownership does the cleanup for you. SELECT FOR UPDATE also locks the row, so two people asking for the last copy at the same instant cannot both get it.')}
{local('tx', 'It needs Postgres. The fail_after_update flag exists only so the lesson can break the handler half way.')}
{viz('rssqlxtx')}
{steps('Read the run', [
    'asha’s loan committed: copies 1, loans 1.',
    'ravi’s first request failed after the UPDATE. The report still says copies 1, loans 1. The rollback put the copy back.',
    'ravi then borrowed the last copy. meera got 409 no copies left, and the book with id 7 got 404. Both of those dropped the transaction early too.',
    'At the end copies plus loans is still 2, the number we started with.'])}
{table(['Postgres isolation', 'Each statement sees', 'Use it when'], [
    ['READ COMMITTED (the default)', 'data committed before the statement began', 'most requests, with FOR UPDATE where two writers race'],
    ['REPEATABLE READ', 'one snapshot for the whole transaction', 'reports that must add up'],
    ['SERIALIZABLE', 'as if transactions ran one at a time, may fail with a retry error', 'complex rules across many rows'],
])}
{scene('GitLab loses six hours of data', '<p>On 31 January 2017 an engineer at GitLab, tired and working late on replication, ran a delete on the primary database server instead of the secondary. About 300 GB was gone in seconds. The team’s <a href="https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/" target="_blank" rel="noopener">postmortem</a> explains that the daily pg_dump backups had been failing without anyone noticing, because the script used tools for an older Postgres version. GitLab.com was down for about 18 hours and data written in about six hours was lost. Transactions protect one change. Only tested backups protect the whole database.</p>')}
{note('Keep transactions short. A transaction that waits on a slow HTTP call holds its row locks and one pool connection the whole time. Do the slow work first, then open the transaction.', 'warn')}
''', kw=['transaction', 'begin', 'commit', 'rollback', 'drop', 'FOR UPDATE', 'row lock', 'isolation', 'READ COMMITTED', 'SERIALIZABLE', 'GitLab', 'backups'])

K.lesson('ship', 'Pools, limits and a lab', f'''
{talk('A pool is a small set of open connections that requests take turns to use, like a few checkout counters in a shop. Opening a Postgres connection is slow, so you keep them open. Each connection also costs Postgres memory, and Postgres allows 100 connections by default for the whole server, so many app copies with large pools can run out. Pick a small max_connections per copy, set an acquire timeout so a request fails fast instead of queueing for ever, and watch the numbers.')}
{show('A pool for production', 'let db = PgPoolOptions::new()\n    .max_connections(10)\n    .min_connections(1)\n    .acquire_timeout(Duration::from_secs(3))\n    .idle_timeout(Duration::from_secs(600))\n    .connect(&std::env::var("DATABASE_URL")?)\n    .await?;',
      {2: 'Copies of the app × max_connections must stay under the server limit, 100 by default.', 4: 'Wait at most 3 seconds for a free connection, then return an error instead of hanging.', 5: 'Close connections nobody has used for 10 minutes.'})}
{lab('a library service', '<ol><li>Install Postgres 16 and sqlx-cli with the steps of lesson 1, and create a <code>library</code> database.</li><li><code>sqlx migrate add create_books</code>, paste the books table, then <code>sqlx migrate run</code>.</li><li>Paste the books example into <code>src/main.rs</code> and <code>cargo run</code>. Send every curl command from this chapter.</li><li>Add a migration <code>create_loans</code>, then the borrow handler from the transaction example. Break it half way and check that the copy comes back.</li><li>Run <code>cargo sqlx prepare</code>, commit <code>.sqlx</code>, then stop Postgres and build with <code>SQLX_OFFLINE=true cargo build</code>.</li><li>Stretch: open two psql windows, run <code>BEGIN</code> and <code>SELECT copies FROM books WHERE id = 1 FOR UPDATE</code> in both, and watch the second one wait until the first commits.</li></ol>')}
{ladder(
    '<p>Postgres keeps the data. sqlx talks to it from async Rust, and the query macros check your SQL while compiling.</p>',
    '<p>One PgPool in the state, migrate!() at start up, query_as! into structs, database errors mapped to 404, 409 and 422, values always bound.</p>',
    '<p>Transactions with begin, commit and rollback on drop, FOR UPDATE for races, .sqlx committed so CI builds offline, a small pool with an acquire timeout.</p>',
    '<p>Choose isolation levels by anomaly, retry serialization failures, plan migrations that do not lock big tables (add a column first, fill it in batches, then add the constraint), and watch pool wait times and slow queries.</p>')}
''', kw=['pool size', 'max_connections', 'acquire_timeout', 'lab', 'library service'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>PgPool</b> in the state, a few connections shared by all handlers, with an acquire timeout.',
    '<b>query!, query_as!, query_scalar!</b> check SQL, columns and types against Postgres while compiling.',
    '<b>Migrations</b> are numbered files, run by migrate!() and recorded in _sqlx_migrations. Never edit one that ran.',
    '<b>.sqlx</b> holds the offline data. Commit it and build CI with SQLX_OFFLINE=true.',
    '<b>Transactions</b>: begin, commit, and rollback when dropped. FOR UPDATE stops two writers taking the same row.'],
    'Axum in production A.3: passwords, tokens, sessions and roles.')}
{files('Three tasks without crates: pick the next migration number, map a database error to a status, and check a borrow is all or nothing.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a connection pool do?', ['Stores backups', 'Keeps a few connections open and lends them to requests', 'Speeds up the CPU', 'Encrypts data'], 1, 'Reuse.', 'Opening a connection is slow.')
K.quiz('e', 'Where do migration files live by default?', ['src/', 'migrations/', 'target/', '.sqlx/'], 1, 'migrations/.', 'migrate!() reads that folder while compiling.')
K.quiz('e', 'What does tx.commit() do?', ['Undoes the changes', 'Saves every change of the transaction together', 'Closes the pool', 'Runs migrations'], 1, 'Saves.', 'Dropping tx without it rolls back.')
K.quiz('m', 'When does sqlx::query! check your SQL?', ['When the request arrives', 'While the program compiles', 'Never', 'When migrations run'], 1, 'Compile time.', 'It asks the database in DATABASE_URL, or reads .sqlx.')
K.quiz('m', 'What is the .sqlx folder for?', ['Logs', 'Saved query data so the build works without a database', 'Backups', 'Migrations'], 1, 'Offline builds.', 'cargo sqlx prepare writes it.')
K.quiz('m', 'A migration already ran in production and has a mistake. What do you do?', ['Edit the file', 'Add a new migration that fixes it', 'Delete _sqlx_migrations', 'Drop the database'], 1, 'Add a new one.', 'sqlx stores a checksum and refuses edited migrations.')
K.quiz('m', 'A handler returns early with ? after the UPDATE, before commit. What happens?', ['The UPDATE stays', 'The transaction is dropped and rolled back', 'Postgres crashes', 'It commits automatically'], 1, 'Rollback on drop.', 'Ownership cleans up.')
K.quiz('m', 'Why does plain query! give Option<i64> for count(*)?', ['A bug', 'Postgres cannot prove the expression is never null', 'count can be negative', 'i64 is too small'], 1, 'Nullability.', 'Write AS "n!" to override.')
K.quiz('h', 'Two requests read copies = 1 at the same time and both take the book. What stops it?', ['A bigger pool', 'SELECT ... FOR UPDATE inside the transaction', 'A Mutex in Rust', 'An index'], 1, 'A row lock.', 'The second reader waits and then sees 0.')
K.quiz('h', 'In sqlx 0.9, why does query(&format!(...)) not compile?', ['format! is slow', 'query() only takes &\'static str or AssertSqlSafe, a speed bump against SQL injection', 'It needs a macro', 'It was removed'], 1, 'SqlSafeStr.', 'Bind values or use QueryBuilder.')
K.quiz('h', 'Five copies of an app each have max_connections(30). Postgres allows 100. What happens under load?', ['Fine', 'They can ask for 150 and run out of connections', 'Postgres adds more', 'sqlx shares them across apps'], 1, '150 > 100.', 'Size pools per copy.')
K.quiz('x', 'Why were GitLab’s pg_dump backups empty in January 2017?', ['The disk was full', 'The script used tools for an older Postgres version and its failures went unnoticed', 'Backups were turned off on purpose', 'Ransomware'], 1, 'Version mismatch.', 'Test restores, not just backups.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The shelf had 2 copies. After the run, how many loans are there?', '2', 'Count commits.', ['asha and ravi committed.', 'The broken try rolled back, meera got 409.', eq('2')], check=2)
K.calc('e', 'Seed data: The Rust Book 3 copies, Rust for Rustaceans 1. Then Zero to Production with 2 is added. What is sum(copies)?', '6', 'Add.', ['3 + 1 + 2.', 'The two failed inserts added nothing.', eq('6')], check=6)
K.calc('m', 'A query takes 5 ms and the pool has 10 connections. Best case queries per second?', '2000', '200 per connection.', ['1000 / 5 = 200.', '200 × 10.', eq('2000')], check=2000)
K.calc('m', 'Postgres allows 100 connections and keeps 3 for superusers. 4 copies of the app share the rest equally. What max_connections per copy?', '24', 'Divide what is left.', ['100 − 3 = 97.', '97 / 4 = 24.25, round down.', eq('24')], check=24)
K.calc('h', 'A transaction holds a row lock for 40 ms. How many borrows of that one book can commit per second at most?', '25', 'One at a time.', ['The lock lets one through at a time.', '1000 / 40.', eq('25')], check=25)
K.calc('h', 'GitLab was down about 18 hours. How many minutes is that?', '1080', '× 60.', ['18 × 60.', 'Restoring from a slow copy took most of it.', eq('1080')], check=1080)

# ------------------------------------------------------------------------------------------------ assignments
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
    (c, l, 200)                             // commit
}
''', 'Work on copies of the numbers, and return the originals on every failure path.', '<p>This is exactly what a transaction gives you: a private copy that becomes real only at commit.</p>')

K.must('Pool', 'One PgPool in the state. Small max_connections per copy, an acquire_timeout.')
K.must('Checked queries', 'query!, query_as!, query_scalar! check SQL and types while compiling. Override nullability with AS "x!".')
K.must('Migrations', 'Numbered files in migrations/, run by migrate!(), recorded in _sqlx_migrations. Add, never edit.')
K.must('Offline', 'cargo sqlx prepare writes .sqlx. Commit it, build CI with SQLX_OFFLINE=true.')
K.must('Transactions', 'begin, commit, rollback on drop. FOR UPDATE for races. Map 23505 to 409, keep details in logs.')

T = K.topic(
    slug='rs-axum-data', topic='rs-axum-data', step=(1, 'Build the service', 'rs-ax1', 'An Axum app with real errors, layers, a database and logins.', 'Advanced'),
    title='sqlx with Postgres: checked queries, migrations and transactions', short='sqlx and Postgres', badge='A.2', minutes=75,
    lead='Put a real Postgres 16 database behind your Axum service with sqlx 0.9: a shared pool, queries the compiler checks, offline query data for CI, migrations run at start up, database errors turned into honest status codes, and transactions that commit or roll back as one.',
    desc='sqlx 0.9.1, Postgres 16, PgPool, PgPoolOptions, query!, query_as!, query_scalar!, compile time checked SQL, nullability override, .sqlx offline, cargo sqlx prepare, SQLX_OFFLINE, migrate!, _sqlx_migrations, sqlx-cli, QueryBuilder, push_bind, SqlSafeStr, AssertSqlSafe, unique violation 409, transaction, begin, commit, rollback, FOR UPDATE, isolation, GitLab 2017',
    summary='Pool, checked queries, .sqlx offline data, migrations, transactions.',
    keywords=['sqlx', 'Postgres', 'query!', 'migrations', 'transactions', 'offline'],
    recap='<p>sqlx checks your SQL while compiling, migrations keep the tables in step with the code, and transactions make several writes happen together or not at all.</p>',
    added='2026-12-25')
