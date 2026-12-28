//@note The encryption comes from the crate aes-gcm, as in the program of lesson two.
// A log that nobody may change, a backup that nobody may change, and a customer who wants to be forgotten.
use aes_gcm::aead::{Aead, Payload};
use aes_gcm::{Aes256Gcm, KeyInit};
use postgres::{Client, NoTls};
use std::collections::HashMap;
use std::{env, error::Error};

type Result<T> = std::result::Result<T, Box<dyn Error>>;
type Key = [u8; 32];

struct Event {
    customer: i32,
    cents: i32,
    private: Vec<u8>,
}

fn events(db: &mut Client) -> Result<Vec<Event>> {
    let rows = db.query("SELECT customer, cents, private FROM events ORDER BY id", &[])?;
    Ok(rows.iter().map(|r| Event { customer: r.get(0), cents: r.get(1), private: r.get(2) }).collect())
}

fn keys(db: &mut Client) -> Result<HashMap<i32, Key>> {
    let rows = db.query("SELECT customer, key FROM keys", &[])?;
    rows.iter().map(|r| Ok((r.get(0), r.get::<_, &[u8]>(1).try_into()?))).collect()
}

fn buy(db: &mut Client, customer: i32, name: &str, street: &str, cents: i32) -> Result<()> {
    let key = match keys(db)?.get(&customer) {
        Some(key) => *key,
        None => {
            let key: Key = rand::random();
            db.execute("INSERT INTO keys VALUES ($1, $2)", &[&customer, &key.as_slice()])?;
            key
        }
    };
    let nonce: [u8; 12] = rand::random();
    let text = serde_json::to_vec(&[name, street])?;
    let label = customer.to_string();
    //@ Only the private part is encrypted.
    let sealed = Aes256Gcm::new(&key.into())
        .encrypt(&nonce.into(), Payload { msg: &text, aad: label.as_bytes() })
        .map_err(|_| "the encryption failed")?;
    let private = [nonce.as_slice(), &sealed].concat();
    db.execute("INSERT INTO events (customer, cents, private) VALUES ($1, $2, $3)", &[&customer, &cents, &private])?;
    Ok(())
}

/// The name in an event, or None if the key does not open it.
fn name(event: &Event, key: &Key) -> Option<String> {
    let (nonce, sealed) = event.private.split_first_chunk::<12>()?;
    let label = event.customer.to_string();
    let payload = Payload { msg: sealed, aad: label.as_bytes() };
    let text = Aes256Gcm::new(&(*key).into()).decrypt(&(*nonce).into(), payload).ok()?;
    let [name, _street]: [String; 2] = serde_json::from_slice(&text).ok()?;
    Some(name)
}

fn show(events: &[Event], keys: &HashMap<i32, Key>) {
    for e in events {
        //@ Without a key the event is still there, but the name is not.
        let who = keys.get(&e.customer).and_then(|key| name(e, key)).unwrap_or("(forgotten)".to_string());
        println!("   customer {}: {} cents, {who}", e.customer, e.cents);
    }
}

fn main() -> Result<()> {
    let mut db = Client::connect(&env::var("SD_PG_DSN")?, NoTls)?;
    //@ A small table with one key for each customer.
    db.batch_execute("CREATE TABLE keys (customer int PRIMARY KEY, key bytea)")?;
    db.batch_execute("CREATE TABLE events (id serial PRIMARY KEY, customer int, cents int, private bytea)")?;
    db.batch_execute(
        //@ The database itself forbids changes of events.
        "CREATE FUNCTION no() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'events are never changed'; END $$",
    )?;
    db.batch_execute("CREATE TRIGGER fixed BEFORE UPDATE OR DELETE ON events FOR EACH ROW EXECUTE FUNCTION no()")?;

    buy(&mut db, 1, "Asha", "Lake Road", 900)?;
    buy(&mut db, 2, "Ben", "Hill Street", 400)?;
    buy(&mut db, 2, "Ben", "Hill Street", 250)?;
    //@ What the backup contains: the events, and in the bad case the keys as well.
    let (backup, backup_with_keys) = (events(&mut db)?, keys(&mut db)?);
    //@ The simple way is closed.
    if let Err(e) = db.execute("DELETE FROM events WHERE customer = 2", &[]) {
        println!("delete the rows: {}", e.as_db_error().map_or("no answer", |refused| refused.message()));
    }

    //@ One row is deleted. The events are not touched.
    db.execute("DELETE FROM keys WHERE customer = 2", &[])?;
    println!("the live system after the key of customer 2 is destroyed");
    show(&events(&mut db)?, &keys(&mut db)?);
    let total: i64 = db.query_one("SELECT sum(cents) FROM events", &[])?.get(0);
    println!("   sales are still right: {total} cents");
    println!("the old backup, opened with the keys of today");
    show(&backup, &keys(&mut db)?);
    println!("the old backup, if the keys were saved in it as well");
    //@ What happens if the keys were in the same backup.
    show(&backup, &backup_with_keys);
    Ok(())
}
