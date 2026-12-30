// A wallet on a double entry ledger, in a real Postgres. The database itself refuses money that comes from nowhere.
use postgres::error::SqlState;
use postgres::{Client, Error, NoTls};
use rand::rngs::StdRng;
use rand::seq::SliceRandom;
use rand::{RngExt, SeedableRng};
use std::{env, thread};

const TABLES: &str = "
    CREATE TABLE account (name text PRIMARY KEY, balance bigint NOT NULL DEFAULT 0, may_go_below_zero bool NOT NULL,
                          //@ A wallet can never fall below zero. Only the account of the bank may.
                          CHECK (may_go_below_zero OR balance >= 0));
    CREATE TABLE entry (transfer bigint NOT NULL, account text NOT NULL REFERENCES account, amount bigint NOT NULL, note text);
    CREATE FUNCTION adds_up() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        //@ The heart of the ledger: all lines of a transfer together are zero.
        IF (SELECT sum(amount) FROM entry WHERE transfer = NEW.transfer) <> 0 THEN
            RAISE EXCEPTION 'transfer % does not add up to zero', NEW.transfer;
        END IF;
        RETURN NULL;
    END $$;
    //@ Checked at the end of the transaction, since after the first line the sum cannot be zero yet.
    CREATE CONSTRAINT TRIGGER adds_up AFTER INSERT ON entry DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION adds_up();
    CREATE INDEX ON entry (transfer);
    //@ A line that has been written stays as it is. The database ignores every attempt to change it.
    CREATE RULE no_update AS ON UPDATE TO entry DO INSTEAD NOTHING;
    CREATE RULE no_delete AS ON DELETE TO entry DO INSTEAD NOTHING;
    INSERT INTO account (name, may_go_below_zero) VALUES
        ('bank', true), ('asha', false), ('bela', false), ('chen', false), ('shop', false), ('fees', false);
";

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Client::connect(&dsn, NoTls)
}

/// The lines say (account, amount in paise). Plus means the account gets it, minus means it gives it.
fn transfer(con: &mut Client, number: i64, lines: &[(&str, i64)], note: &str) -> Result<(), Error> {
    let mut lines = lines.to_vec();
    //@ Always the same order of accounts, so two transfers never wait for each other in a circle.
    lines.sort(); // always in the same order, so no deadlock
    let mut tx = con.transaction()?;
    for (name, amount) in lines {
        tx.execute("UPDATE account SET balance = balance + $1 WHERE name = $2", &[&amount, &name])?;
        tx.execute("INSERT INTO entry VALUES ($1, $2, $3, $4)", &[&number, &name, &amount, &note])?;
    }
    tx.commit()
}

fn balances(db: &mut Client) -> Result<String, Error> {
    let rows = db.query("SELECT name, balance FROM account ORDER BY name", &[])?;
    let all: Vec<_> = rows.iter().map(|row| format!("{} {:.2}", row.get::<_, &str>(0), row.get::<_, i64>(1) as f64 / 100.0)).collect();
    Ok(all.join(", "))
}

fn busy(seed: i64) -> Result<(), Error> {
    let mut dice = StdRng::seed_from_u64(seed as u64);
    let mut friends = ["asha", "bela", "chen"];
    let mut con = connect()?;
    for n in 0..100 {
        friends.shuffle(&mut dice);
        let amount = dice.random_range(1..30_000);
        match transfer(&mut con, 1000 * seed + n, &[(friends[0], -amount), (friends[1], amount)], "between friends") {
            Err(e) if e.code() == Some(&SqlState::CHECK_VIOLATION) => {} // not enough money, nothing happened
            other => other?,
        }
    }
    Ok(())
}

fn main() -> Result<(), Error> {
    let db = &mut connect()?;
    db.batch_execute(TABLES)?;
    transfer(db, 1, &[("bank", -100_000), ("asha", 100_000)], "Asha loads her wallet")?;
    transfer(db, 2, &[("asha", -45_000), ("shop", 44_100), ("fees", 900)], "teapot, 2 percent fee")?;
    println!("{}", balances(db)?);

    for (number, lines) in [(3, [("asha", -90_000), ("shop", 90_000)]), (4, [("asha", -100), ("shop", 99)])] {
        if let Err(e) = transfer(db, number, &lines, "wrong") {
            let reason = e.as_db_error().map_or(e.to_string(), |refused| refused.message().to_string());
            println!("transfer {number} refused: {}", reason.replace("new row for relation \"account\" violates ", ""));
        }
    }

    transfer(db, 5, &[("shop", -44_100), ("fees", -900), ("asha", 45_000)], "takes back transfer 2")?;
    println!("{}", balances(db)?);

    let crowd: Vec<_> = (1..=8).map(|seed| thread::spawn(move || busy(seed))).collect();
    for one in crowd {
        one.join().expect("a thread stopped in a panic")?;
    }
    let row = db.query_one("SELECT sum(balance)::bigint, min(balance) FILTER (WHERE name <> 'bank') FROM account", &[])?;
    let (total, lowest): (i64, i64) = (row.get(0), row.get(1));
    let row = db.query_one(
        "SELECT count(*) FROM account a WHERE balance <>
         (SELECT coalesce(sum(amount), 0) FROM entry e WHERE e.account = a.name)",
        &[],
    )?;
    let wrong: i64 = row.get(0);
    println!("after 800 attempts by 8 threads: sum of all accounts {total}");
    println!("any wallet below zero? {}   balances that do not match their entries: {wrong}", lowest < 0);
    Ok(())
}
