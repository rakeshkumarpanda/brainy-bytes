// A.2 sqlx with Postgres: checked queries, migrations and transactions
// Example "glue" from the lesson. It does NOT compile on purpose: read the error, then fix it. It needs these crates in Cargo.toml: axum = "0.8.9", tokio = { version = "1.55", features = ["macros", "rt-multi-thread", "net", "signal", "time"] }, serde = { version = "1", features = ["derive"] }, serde_json = "1", sqlx = { version = "0.9.1", default-features = false, features = ["runtime-tokio", "postgres", "macros", "migrate"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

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
