// 3.1 Database basics for design
// Program "rules" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// The database refuses rows that break the rules of the tables. We try one good order and four bad ones.
use postgres::{Client, NoTls};

const TABLES: &str = "
    CREATE TABLE customer (
        id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        name  text NOT NULL,
        email text NOT NULL UNIQUE
    );
    CREATE TABLE orders (
        id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        customer_id bigint NOT NULL REFERENCES customer (id),
        amount      integer NOT NULL CHECK (amount > 0)
    );
    INSERT INTO customer (name, email) VALUES ('Asha', 'asha@shop.example')";

fn main() -> Result<(), postgres::Error> {
    let dsn = std::env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    db.batch_execute(TABLES)?;

    let tries = [
        ("a normal order", "INSERT INTO orders (customer_id, amount) VALUES (1, 450)"),
        ("same email again", "INSERT INTO customer (name, email) VALUES ('Asha K', 'asha@shop.example')"),
        ("order of nobody", "INSERT INTO orders (customer_id, amount) VALUES (77, 450)"),
        ("negative amount", "INSERT INTO orders (customer_id, amount) VALUES (1, -5)"),
        ("delete a buyer in use", "DELETE FROM customer WHERE id = 1"),
    ];
    for (name, sql) in tries {
        let Err(error) = db.execute(sql, &[]) else {
            println!("{name:22} accepted");
            continue;
        };
        match error.as_db_error() {
            Some(refused) => println!("{name:22} refused  {}  {}", refused.code().code(), refused.message()),
            None => return Err(error), // no answer from the database, for example a broken connection
        }
    }
    let left = db.query_one("SELECT (SELECT count(*) FROM customer), (SELECT count(*) FROM orders)", &[])?;
    println!("customers: {}  orders: {}", left.get::<_, i64>(0), left.get::<_, i64>(1));
    Ok(())
}
