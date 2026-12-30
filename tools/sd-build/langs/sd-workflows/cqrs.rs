//@note Every method gets the connection as an argument, because two pictures and the main program use the same one. The counts come back as a BTreeMap, which is sorted by the name of the dish.
// One list of events, two pictures made from it. One is late, one is wrong and is painted again.
use postgres::{Client, Error, NoTls};
use serde_json::json;
use std::{collections::BTreeMap, env};

fn happened(db: &mut Client, kind: &str, dish: &str) -> Result<i64, Error> {
    let data = json!({"dish": dish}).to_string();
    let sql = "INSERT INTO event (type, data) VALUES ($1, $2::text::jsonb) RETURNING nr";
    Ok(db.query_one(sql, &[&kind, &data])?.get(0))
}

fn counts(db: &mut Client, table: &str) -> Result<BTreeMap<String, i32>, Error> {
    let rows = db.query(&format!("SELECT dish, sold FROM {table}"), &[])?;
    Ok(rows.iter().map(|row| (row.get(0), row.get(1))).collect())
}

/// Reads the events in order and keeps one table. Table and place change in one transaction.
struct Picture {
    table: &'static str,
    count_cancelled: bool,
}

impl Picture {
    fn new(db: &mut Client, table: &'static str, count_cancelled: bool) -> Result<Picture, Error> {
        db.batch_execute(&format!("CREATE TABLE {table} (dish text PRIMARY KEY, sold int)"))?;
        db.execute("INSERT INTO place VALUES ($1, 0)", &[&table])?;
        Ok(Picture { table, count_cancelled })
    }

    fn place(&self, db: &mut Client) -> Result<i64, Error> {
        Ok(db.query_one("SELECT nr FROM place WHERE reader = $1", &[&self.table])?.get(0))
    }

    fn catch_up(&self, db: &mut Client, at_most: i64) -> Result<usize, Error> {
        let (table, place) = (self.table, self.place(db)?);
        //@ The table and the place change together, so nothing is counted twice after a crash.
        let mut tx = db.transaction()?;
        let sql = "SELECT nr, type, data->>'dish' FROM event WHERE nr > $1 ORDER BY nr LIMIT $2";
        let rows = tx.query(sql, &[&place, &at_most])?;
        for row in &rows {
            let change = match row.get(1) {
                "Ordered" => 1,
                //@ With count_cancelled the cancellation is ignored. This is the mistake.
                "Cancelled" if self.count_cancelled => 0,
                _ => -1,
            };
            let sql = format!("INSERT INTO {table} VALUES ($1, $2) ON CONFLICT (dish) DO UPDATE SET sold = {table}.sold + $2");
            tx.execute(&sql, &[&row.get::<_, &str>(2), &change])?;
        }
        if let Some(last) = rows.last() {
            //@ The same transaction as the counts.
            tx.execute("UPDATE place SET nr = $1 WHERE reader = $2", &[&last.get::<_, i64>(0), &table])?;
        }
        tx.commit()?;
        Ok(rows.len())
    }
}

fn main() -> Result<(), Error> {
    let db = &mut Client::connect(&env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into()), NoTls)?;
    db.batch_execute("CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, type text, data jsonb)")?;
    //@ How far each picture has read.
    db.batch_execute("CREATE TABLE place (reader text PRIMARY KEY, nr bigint)")?;

    let sales = Picture::new(db, "sales", true)?; // the programmer forgot that orders can be cancelled
    for dish in ["dosa", "idli", "dosa", "vada", "dosa"] {
        happened(db, "Ordered", dish)?;
    }
    happened(db, "Cancelled", "dosa")?;
    sales.catch_up(db, 1000)?;
    println!("picture: {:?}", counts(db, "sales")?);

    //@ The write side returns the number of the new event.
    let mine = happened(db, "Ordered", "idli")?;
    println!("my order is event {mine}, the picture is at {}: {:?}", sales.place(db)?, counts(db, "sales")?);
    //@ Wait for the picture, not for a fixed time.
    while sales.place(db)? < mine {
        sales.catch_up(db, 1)?; // wait until the picture has seen my own change
    }
    println!("after waiting, the picture is at {}: {:?}", sales.place(db)?, counts(db, "sales")?);

    //@ A second picture, painted from event 1.
    let better = Picture::new(db, "sales_v2", false)?; // a new table beside the old one
    let mut rounds = 0;
    while better.catch_up(db, 3)? > 0 {
        rounds += 1;
    }
    println!("painted again in {rounds} rounds: {:?}", counts(db, "sales_v2")?);
    let mut tx = db.transaction()?;
    tx.batch_execute("DROP TABLE sales")?;
    //@ Both changes become visible in one moment.
    tx.batch_execute("ALTER TABLE sales_v2 RENAME TO sales")?;
    tx.commit()?;
    println!("readers now see: {:?}", counts(db, "sales")?);
    Ok(())
}
