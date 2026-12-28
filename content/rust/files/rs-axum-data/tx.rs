// A.2 sqlx with Postgres: checked queries, migrations and transactions
// Example "tx" from the lesson. It needs these crates in Cargo.toml: axum = "0.8.9", tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1", sqlx = { version = "0.9.1", default-features = false, features = ["runtime-tokio", "postgres", "macros", "migrate"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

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
    let app = Router::new().route("/borrow", post(borrow)).route("/report", get(report)).with_state(db);
    let port = std::env::var("PORT").unwrap_or_else(|_| "3000".into());
    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await?;
    println!("listening on {}", listener.local_addr()?);
    axum::serve(listener, app).await?;
    Ok(())
}
