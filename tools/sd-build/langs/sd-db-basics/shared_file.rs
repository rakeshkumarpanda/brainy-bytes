//@note The compiler of Rust forbids two threads to change the same variable without a lock. It knows nothing about a file, so the accident is possible here too. The function thread::scope waits for both threads at its end. The text speaks of line 29, which is the line with UPDATE in this version.
// Two shop assistants sell the same book at the same moment, five times. First the stock is a number in a file,
// then it is a row in Postgres.
use postgres::{Client, NoTls};
use serde_json::{Value, json};
use std::path::Path;
use std::sync::Barrier;
use std::{env, error::Error, fs, thread};

type Result<T> = std::result::Result<T, Box<dyn Error + Send + Sync>>;

fn connect() -> Result<Client> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Ok(Client::connect(&dsn, NoTls)?)
}

fn read_stock(path: &Path) -> Result<i64> {
    let content: Value = serde_json::from_str(&fs::read_to_string(path)?)?;
    content["stock"].as_i64().ok_or("the file has no stock".into())
}

fn sell_from_file(path: &Path, both_have_read: &Barrier) -> Result<()> {
    for _ in 0..5 {
        both_have_read.wait();
        //@ Read the whole file and pick the number out of it.
        let stock = read_stock(path)?;
        both_have_read.wait();
        let fresh = path.with_extension(format!("{:?}", thread::current().id()));
        fs::write(&fresh, json!({"stock": stock - 1}).to_string())?;
        //@ Write the new number. Whoever writes last wins, and the other sale disappears.
        fs::rename(fresh, path)?;
    }
    Ok(())
}

fn sell_from_database(both_have_read: &Barrier) -> Result<()> {
    let mut db = connect()?;
    for _ in 0..5 {
        both_have_read.wait();
        //@ We send the change itself, minus one, and not a number that we calculated.
        db.execute("UPDATE book SET stock = stock - 1 WHERE title = 'Dune'", &[])?;
    }
    Ok(())
}

fn two_assistants(job: impl Fn() -> Result<()> + Sync) -> Result<()> {
    thread::scope(|people| {
        let both = [people.spawn(&job), people.spawn(&job)];
        both.into_iter().try_for_each(|person| person.join().expect("a thread stopped with a panic"))
    })
}

fn main() -> Result<()> {
    //@ A barrier is a meeting point. Both threads must arrive before either goes on.
    let both_have_read = Barrier::new(2); // makes the two assistants act at the same moment
    let folder = env::temp_dir().join(format!("shop-{}", std::process::id()));
    fs::create_dir_all(&folder)?;
    let path = folder.join("stock.json");

    fs::write(&path, json!({"stock": 100}).to_string())?;
    two_assistants(|| sell_from_file(&path, &both_have_read))?;
    println!("file:     10 books sold, stock went from 100 to {}", read_stock(&path)?);

    let mut db = connect()?;
    db.batch_execute("CREATE TABLE book (title text, stock integer); INSERT INTO book VALUES ('Dune', 100)")?;
    //@ The same two assistants, the same ten sales, now through the database.
    two_assistants(|| sell_from_database(&both_have_read))?;
    let left: i32 = db.query_one("SELECT stock FROM book", &[])?.get(0);
    println!("Postgres: 10 books sold, stock went from 100 to {left}");
    Ok(())
}
