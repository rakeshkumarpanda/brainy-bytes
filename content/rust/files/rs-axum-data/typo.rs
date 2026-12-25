// A.2 sqlx with Postgres: checked queries, migrations and transactions
// Example "typo" from the lesson. It does NOT compile on purpose: read the error, then fix it. It needs these crates in Cargo.toml: axum = "0.8.9", tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1", sqlx = { version = "0.9.1", default-features = false, features = ["runtime-tokio", "postgres", "macros", "migrate"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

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
