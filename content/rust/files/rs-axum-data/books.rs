// A.2 sqlx with Postgres: checked queries, migrations and transactions
// Example "books" from the lesson. It needs these crates in Cargo.toml: axum = "0.8.9", tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1", sqlx = { version = "0.9.1", default-features = false, features = ["runtime-tokio", "postgres", "macros", "migrate"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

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
        .with_state(db);
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await?;
    println!("listening on {}", listener.local_addr()?);
    axum::serve(listener, app).await?;
    Ok(())
}
