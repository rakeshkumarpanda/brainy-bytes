// 4.4 Databases: SQLite and sqlx
// Example "basics" from the lesson. It needs these crates in Cargo.toml: rusqlite = { version = "0.37", features = ["bundled"] }
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use rusqlite::{params, Connection, Result};

#[derive(Debug)]
struct Student {
    id: i64,
    name: String,
    marks: u32,
}

fn main() -> Result<()> {
    let db = Connection::open_in_memory()?;        // a file path works the same way
    db.execute("CREATE TABLE student (id INTEGER PRIMARY KEY, name TEXT NOT NULL, marks INTEGER)", [])?;
    for (name, marks) in [("Asha", 91), ("Ravi", 78), ("Meera", 85)] {
        db.execute("INSERT INTO student (name, marks) VALUES (?1, ?2)", params![name, marks])?;
    }
    let mut stmt = db.prepare("SELECT id, name, marks FROM student WHERE marks >= ?1 ORDER BY marks DESC")?;
    let rows = stmt.query_map([80], |r| Ok(Student { id: r.get(0)?, name: r.get(1)?, marks: r.get(2)? }))?;
    for s in rows {
        println!("{:?}", s?);
    }
    let avg: f64 = db.query_row("SELECT AVG(marks) FROM student", [], |r| r.get(0))?;
    println!("class average: {avg:.1}");
    Ok(())
}
