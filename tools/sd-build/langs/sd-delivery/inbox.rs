//@note A connection and a transaction of the crate postgres share the trait GenericClient, so the same function works with either of them. A transaction that ends without a commit is taken back.
// The same event arrives more than once and in the wrong order. A stock program with and without an inbox.
use postgres::{Client, Error, GenericClient, NoTls};
use std::env;

struct Event {
    id: &'static str,
    item: &'static str,
    pieces: i32,
}

fn sold_naive(db: &mut impl GenericClient, event: &Event) -> Result<(), Error> {
    db.execute("UPDATE stock SET pieces = pieces - $1 WHERE item = $2", &[&event.pieces, &event.item])?;
    Ok(())
}

fn sold(db: &mut Client, event: &Event) -> Result<(), Error> {
    //@ The number in the book and the change in the stock belong together.
    let mut tx = db.transaction()?;
    //@ If the id is there, no row is inserted and the count is 0.
    let new = tx.execute("INSERT INTO inbox VALUES ($1) ON CONFLICT DO NOTHING", &[&event.id])?;
    //@ Only the first delivery does the work.
    if new == 1 {
        sold_naive(&mut tx, event)?;
    }
    tx.commit()
}

/// Says whether the price was taken.
fn new_price(db: &mut Client, item: &str, rupees: i32, version: i32) -> Result<bool, Error> {
    //@ Take the change only if it is newer than what we have.
    let rows = db.execute(
        "INSERT INTO price VALUES ($1, $2, $3)
         ON CONFLICT (item) DO UPDATE SET rupees = excluded.rupees, version = excluded.version
         WHERE price.version < excluded.version",
        &[&item, &rupees, &version],
    )?;
    Ok(rows == 1)
}

fn main() -> Result<(), Error> {
    let mut db = Client::connect(&env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into()), NoTls)?;
    //@ In the inbox stands one row for each event that was handled, and in price the version of the last change that was taken.
    db.batch_execute(
        "CREATE TABLE stock (item text PRIMARY KEY, pieces int);
         CREATE TABLE inbox (event_id text PRIMARY KEY, done_at timestamptz DEFAULT now());
         CREATE TABLE price (item text PRIMARY KEY, rupees int, version int)",
    )?;

    let tea = |id, pieces| Event { id, item: "tea", pieces };
    let arrived = [
        tea("e1", 2),
        tea("e2", 1),
        tea("e2", 1), // the relay crashed after sending
        tea("e1", 2),
        tea("e2", 1), // our own restart
        tea("e3", 4),
    ];
    type Handler = fn(&mut Client, &Event) -> Result<(), Error>;
    let handlers: [(&str, Handler); 2] = [("sold_naive", sold_naive), ("sold", sold)];
    for (name, handler) in handlers {
        db.batch_execute("DELETE FROM stock; INSERT INTO stock VALUES ('tea', 20)")?;
        for event in &arrived {
            handler(&mut db, event)?;
        }
        let left: i32 = db.query_one("SELECT pieces FROM stock", &[])?.get(0);
        println!("{name:11} {} deliveries of 3 events, 20 pieces became {left}", arrived.len());
    }
    let rows = db.query("SELECT event_id FROM inbox ORDER BY event_id", &[])?;
    println!("in the inbox: {:?}", rows.iter().map(|row| row.get(0)).collect::<Vec<String>>());

    for (rupees, version) in [(40, 1), (45, 3), (42, 2), (45, 3)] {
        let taken = new_price(&mut db, "tea", rupees, version)?;
        println!("price {rupees}, version {version}: {}", if taken { "taken" } else { "ignored, it is not newer" });
    }
    println!("price of tea: {}", db.query_one("SELECT rupees FROM price", &[])?.get::<_, i32>(0));
    Ok(())
}
