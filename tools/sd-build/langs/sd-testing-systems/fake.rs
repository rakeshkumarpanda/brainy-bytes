//@note The real database is SQLite here too, through the crate rusqlite. Its feature bundled brings the database with it. In Rust a failed insert is not a crash but an error that comes back, and here register does not know what to do with it either.
//@varies The word failed stands here in place of crashed, because the program goes on with an error value. The message of the database is the same.
// The same small test against a stand-in that we wrote ourselves, and against a real database.
use rusqlite::{Connection, Error};

trait Store {
    fn add(&mut self, email: &str) -> Result<(), Error>;
    fn count(&self) -> Result<i64, Error>;
}

#[derive(Default)]
struct FakeStore {
    // quick, polite, and only as clever as we were
    rows: Vec<String>,
}

impl Store for FakeStore {
    fn add(&mut self, email: &str) -> Result<(), Error> {
        self.rows.push(email.to_string());
        Ok(())
    }

    fn count(&self) -> Result<i64, Error> {
        Ok(self.rows.len() as i64)
    }
}

struct SqlStore {
    db: Connection,
}

impl SqlStore {
    fn new() -> Result<Self, Error> {
        let db = Connection::open_in_memory()?;
        db.execute("create table users (email text unique)", [])?;
        Ok(SqlStore { db })
    }
}

impl Store for SqlStore {
    fn add(&mut self, email: &str) -> Result<(), Error> {
        self.db.execute("insert into users values (?)", [email])?;
        Ok(())
    }

    fn count(&self) -> Result<i64, Error> {
        self.db.query_row("select count(*) from users", [], |row| row.get(0))
    }
}

fn register(store: &mut dyn Store, email: &str) -> Result<String, Error> {
    // the code that we want to test
    store.add(email.trim())?;
    Ok("welcome".to_string())
}

fn check(name: &str, store: &mut dyn Store) -> Result<(), Error> {
    let mut results = Vec::new();
    for email in ["rao@mail.example", " lee@mail.example ", "rao@mail.example"] {
        results.push(register(store, email).unwrap_or_else(|error| format!("failed: {error}")));
    }
    println!("{name}\n   {results:?}\n   {}", store.count()?);
    Ok(())
}

fn main() -> Result<(), Error> {
    check("FakeStore", &mut FakeStore::default())?;
    check("SqlStore", &mut SqlStore::new()?)
}
