//@note The method transaction of the crate postgres begins a transaction. If it is dropped before commit, for example because of an error, the database rolls it back.
// Notifications on a real Postgres: a repeated event, a bundle of likes, and a worker that dies at the worst moment.
use postgres::{Client, Error, NoTls};
use std::collections::BTreeMap;
use std::env;

fn event(db: &mut Client, event_id: &str, user: &str, topic: &str, who: &str) -> Result<(), Error> {
    let mut tx = db.transaction()?; // both rows or none
    //@ The inbox pattern: an event id can be written down only once.
    if tx.execute("INSERT INTO seen VALUES ($1) ON CONFLICT DO NOTHING", &[&event_id])? == 0 {
        println!("  {event_id} known already, nothing to do");
        return Ok(());
    }
    //@ If a bundle waits already, make it larger instead of adding a new one.
    let bundle = tx.query_one(
        "INSERT INTO notice (user_id, topic, people, last_who) VALUES ($1, $2, 1, $3)
         ON CONFLICT (user_id, topic) WHERE state = 'waiting'
         DO UPDATE SET people = notice.people + 1, last_who = excluded.last_who
         RETURNING people",
        &[&user, &topic, &who],
    )?;
    tx.commit()?;
    println!("  {event_id} {who} likes {topic}: the bundle holds {}", bundle.get::<_, i32>(0));
    Ok(())
}

#[derive(Default)]
struct Phone {
    screen: BTreeMap<String, String>, // what it shows: one line for each collapse id
    sounds: u32,
}

impl Phone {
    fn push(&mut self, collapse_id: String, text: &str) {
        self.sounds += 1;
        //@ The phone replaces an older line that has the same collapse id.
        self.screen.insert(collapse_id, text.to_string());
    }
}

fn worker(db: &mut Client, phone: &mut Phone, name: &str, dies: bool) -> Result<(), Error> {
    //@ Several workers can take work without waiting for each other.
    let waiting = db.query_opt(
        "SELECT id, user_id, topic, people, last_who FROM notice
         WHERE state = 'waiting' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED",
        &[],
    )?;
    let Some(row) = waiting else {
        println!("  {name}: nothing waits");
        return Ok(());
    };
    let (number, user, topic, people, who): (i64, &str, &str, i32, &str) = (row.get(0), row.get(1), row.get(2), row.get(3), row.get(4));
    let text = match people {
        1 => format!("{who} likes {topic}"),
        _ => format!("{who} and {} others like {topic}", people - 1),
    };
    // the push service shows the text on the phone
    phone.push(format!("{user}/{topic}"), &text);
    println!("  {name} sent: {text}");
    if dies {
        println!("  {name} dies before it can write that down");
        return Ok(());
    }
    db.execute("UPDATE notice SET state = 'sent' WHERE id = $1", &[&number])?;
    Ok(())
}

fn main() -> Result<(), Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    let mut db = Client::connect(&dsn, NoTls)?;
    db.batch_execute("CREATE TABLE seen (event_id text PRIMARY KEY)")?;
    db.batch_execute(
        "CREATE TABLE notice (
             id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
             user_id text, topic text, people int, last_who text, state text DEFAULT 'waiting')",
    )?;
    //@ For each person and topic there can be only one bundle that is still waiting.
    db.batch_execute("CREATE UNIQUE INDEX one_open_bundle ON notice (user_id, topic) WHERE state = 'waiting'")?;

    println!("events arrive");
    for (number, who) in [(1, "asha"), (2, "carl"), (2, "carl"), (3, "dev")] {
        event(&mut db, &format!("e{number}"), "ben", "your photo", who)?;
    }
    println!("the workers");
    let mut phone = Phone::default();
    worker(&mut db, &mut phone, "worker 1", true)?;
    worker(&mut db, &mut phone, "worker 2", false)?;
    worker(&mut db, &mut phone, "worker 2", false)?;
    let lines: Vec<&String> = phone.screen.values().collect();
    println!("the phone of Ben made {} sounds and shows {lines:?}", phone.sounds);
    Ok(())
}
