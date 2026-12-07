// 4.4 Databases: SQLite and sqlx
// Example "tx" from the lesson. It needs these crates in Cargo.toml: rusqlite = { version = "0.37", features = ["bundled"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use rusqlite::{params, Connection, Result};

fn transfer(db: &mut Connection, from: &str, to: &str, amount: i64) -> Result<bool> {
    let tx = db.transaction()?;                           // BEGIN
    tx.execute("UPDATE account SET balance = balance - ?1 WHERE name = ?2", params![amount, from])?;
    let left: i64 = tx.query_row("SELECT balance FROM account WHERE name = ?1", [from], |r| r.get(0))?;
    if left < 0 {
        return Ok(false);                                 // tx dropped here: ROLLBACK
    }
    tx.execute("UPDATE account SET balance = balance + ?1 WHERE name = ?2", params![amount, to])?;
    tx.commit()?;                                         // COMMIT: both changes or neither
    Ok(true)
}

fn show(db: &Connection) -> Result<String> {
    let mut stmt = db.prepare("SELECT name, balance FROM account ORDER BY name")?;
    let all: Vec<String> = stmt.query_map([], |r| Ok(format!("{}={}", r.get::<_, String>(0)?, r.get::<_, i64>(1)?)))?
        .collect::<Result<_>>()?;
    Ok(all.join(", "))
}

fn main() -> Result<()> {
    let mut db = Connection::open_in_memory()?;
    db.execute_batch("CREATE TABLE account (name TEXT PRIMARY KEY, balance INTEGER);
                      INSERT INTO account VALUES ('asha', 100), ('ravi', 20);")?;
    println!("start:            {}", show(&db)?);
    println!("asha sends 30:    {} -> {}", transfer(&mut db, "asha", "ravi", 30)?, show(&db)?);
    println!("ravi sends 500:   {} -> {}", transfer(&mut db, "ravi", "asha", 500)?, show(&db)?);
    Ok(())
}
