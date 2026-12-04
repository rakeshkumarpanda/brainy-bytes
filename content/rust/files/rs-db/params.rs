// 4.4 Databases: SQLite and sqlx
// Example "params" from the lesson. It needs these crates in Cargo.toml: rusqlite = { version = "0.37", features = ["bundled"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use rusqlite::{params, Connection, OptionalExtension, Result};

fn main() -> Result<()> {
    let db = Connection::open_in_memory()?;
    db.execute("CREATE TABLE user (name TEXT, role TEXT)", [])?;
    db.execute("INSERT INTO user VALUES ('asha', 'admin'), ('ravi', 'reader')", [])?;

    let typed = "nobody' OR '1'='1";                     // what an attacker might type
    let unsafe_sql = format!("SELECT COUNT(*) FROM user WHERE name = '{typed}'");
    let n: i64 = db.query_row(&unsafe_sql, [], |r| r.get(0))?;
    println!("glued into the SQL text: {n} rows match (wrong, the quote changed the query)");

    let n: i64 = db.query_row("SELECT COUNT(*) FROM user WHERE name = ?1", params![typed], |r| r.get(0))?;
    println!("passed as a parameter:   {n} rows match (right, it is only a name)");

    let role: Option<String> = db
        .query_row("SELECT role FROM user WHERE name = ?1", ["ravi"], |r| r.get(0))
        .optional()?;                                     // no row gives None, not an error
    println!("ravi is {role:?}");
    let role: Option<String> = db.query_row("SELECT role FROM user WHERE name = ?1", ["zoya"], |r| r.get(0)).optional()?;
    println!("zoya is {role:?}");
    Ok(())
}
