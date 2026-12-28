//@note A transaction that is dropped without commit is rolled back. So the program calls commit only when every seat of the group was there.
// A seat is held for some minutes while the buyer pays. We move our own clock, the database is a real Postgres.
use postgres::types::ToSql;
use postgres::{Client, Error, NoTls};
use std::env;

const SECONDS: i32 = 600; // the length of a hold

/// Changes all these seats or none of them, and says which of the two happened.
fn all_or_none(db: &mut Client, seats: &[&str], sql: &str, values: &[&(dyn ToSql + Sync)]) -> Result<bool, Error> {
    let mut tx = db.transaction()?;
    let got = tx.execute(sql, values)?;
    //@ One seat of the group was gone. Undo everything.
    if got < seats.len() as u64 {
        tx.rollback()?; // one seat was gone, so give the others back
        return Ok(false);
    }
    tx.commit()?;
    Ok(true)
}

/// All seats or none. A hold that has run out counts as free, nobody has to clean up first.
fn hold(db: &mut Client, who: &str, seats: &[&str], now: i32) -> Result<bool, Error> {
    //@ A seat can be taken if it is free, or if its hold has run out. Sorted, so that no deadlock can arise.
    let sql = "
        WITH mine AS (SELECT id FROM seat WHERE id = ANY($1)
                      AND (state = 'free' OR (state = 'held' AND until <= $2)) ORDER BY id FOR UPDATE)
        UPDATE seat SET state = 'held', holder = $3, until = $4 FROM mine WHERE seat.id = mine.id";
    all_or_none(db, seats, sql, &[&seats, &now, &who, &(now + SECONDS)])
}

/// The money has arrived. The seats are sold only if they still belong to this buyer.
fn pay(db: &mut Client, who: &str, seats: &[&str], now: i32) -> Result<bool, Error> {
    //@ Four conditions: these seats, this person, still held, and the time not over.
    let sql = "
        UPDATE seat SET state = 'sold', until = NULL
        WHERE id = ANY($1) AND holder = $2 AND state = 'held' AND until > $3";
    all_or_none(db, seats, sql, &[&seats, &who, &now])
}

fn show(db: &mut Client, now: i32, what: &str, answer: bool) -> Result<(), Error> {
    let mut all = Vec::new();
    for row in db.query("SELECT id, state, holder, until FROM seat ORDER BY id", &[])? {
        let (id, state): (&str, &str) = (row.get(0), row.get(1));
        let (holder, until): (Option<&str>, Option<i32>) = (row.get(2), row.get(3));
        all.push(match (state, holder, until) {
            ("held", Some(holder), Some(end)) if end > now => format!("{id}:held by {holder}"),
            ("held", ..) => format!("{id}:run out"),
            _ => format!("{id}:{state}"),
        });
    }
    println!("{now:4} s  {what:28} {:3}   {}", if answer { "yes" } else { "no" }, all.join(" "));
    Ok(())
}

fn main() -> Result<(), Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    let db = &mut Client::connect(&dsn, NoTls)?;
    //@ The CHECK is a rule of the table: whoever is not free has an owner.
    db.batch_execute(
        "CREATE TABLE seat (id text PRIMARY KEY, state text NOT NULL DEFAULT 'free',
                            holder text, until int, CHECK (state = 'free' OR holder IS NOT NULL));
         INSERT INTO seat (id) SELECT 'A' || n FROM generate_series(1, 5) n",
    )?;

    let answer = hold(db, "Asha", &["A1", "A2"], 0)?;
    show(db, 0, "Asha holds A1 A2", answer)?;
    let answer = hold(db, "Bela", &["A2", "A3"], 60)?;
    show(db, 60, "Bela wants A2 A3", answer)?;
    let answer = hold(db, "Bela", &["A3", "A4"], 90)?;
    show(db, 90, "Bela holds A3 A4", answer)?;
    let answer = pay(db, "Asha", &["A1", "A2"], 300)?;
    show(db, 300, "Asha pays", answer)?;
    let answer = hold(db, "Chen", &["A3"], 700)?;
    show(db, 700, "Chen holds A3, Bela is late", answer)?;
    let answer = pay(db, "Bela", &["A3", "A4"], 705)?;
    show(db, 705, "Bela's money arrives", answer)
}
