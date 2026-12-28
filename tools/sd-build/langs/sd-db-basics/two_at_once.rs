//@note The two buyers are two threads, each with its own connection, and a Barrier is the point where they meet. A thread returns its notes when it is joined, so no shared list is needed.
// Two people buy the last concert seats at the same moment. Four ways to write the same purchase.
use postgres::{Client, Error, IsolationLevel, NoTls, Transaction, error::SqlState};
use std::{env, sync::Barrier, thread};

/// One way to buy a seat. It calls meet at the moment when both buyers shall be at the same place.
type Style = fn(&mut Transaction, &dyn Fn()) -> Result<(), Error>;

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    Client::connect(&dsn, NoTls)
}

fn read_then_write(t: &mut Transaction, meet: &dyn Fn()) -> Result<(), Error> {
    let seats: i32 = t.query_one("SELECT seats FROM show WHERE id = 1", &[])?.get(0);
    //@ The two buyers wait for each other here, so that the race happens every time.
    meet(); // both have read the same number now
    t.execute("UPDATE show SET seats = $1 WHERE id = 1", &[&(seats - 1)])?;
    Ok(())
}

fn lock_first(t: &mut Transaction, meet: &dyn Fn()) -> Result<(), Error> {
    meet();
    //@ FOR UPDATE locks the row until the transaction ends.
    let seats: i32 = t.query_one("SELECT seats FROM show WHERE id = 1 FOR UPDATE", &[])?.get(0);
    t.execute("UPDATE show SET seats = $1 WHERE id = 1", &[&(seats - 1)])?;
    Ok(())
}

fn one_statement(t: &mut Transaction, meet: &dyn Fn()) -> Result<(), Error> {
    meet();
    //@ The database reads and writes in one step.
    t.execute("UPDATE show SET seats = seats - 1 WHERE id = 1", &[])?;
    Ok(())
}

fn one_try(c: &mut Client, style: Style, level: IsolationLevel, meet: &dyn Fn()) -> Result<(), Error> {
    //@ The isolation level says how strictly this transaction is kept apart from others.
    let mut transaction = c.build_transaction().isolation_level(level).start()?;
    style(&mut transaction, meet)?;
    transaction.commit()
}

/// Buys one seat and returns a note for every try that the database refused.
fn buy(style: Style, level: IsolationLevel, barrier: &Barrier) -> Result<Vec<String>, Error> {
    let mut c = connect()?;
    let mut notes = vec![];
    for attempt in 1..=3 {
        // only the first try waits for the other buyer
        let meet = || {
            if attempt == 1 {
                barrier.wait();
            }
        };
        let Err(error) = one_try(&mut c, style, level, &meet) else { break };
        match error.as_db_error() {
            //@ A refused transaction is not a disaster. It is tried again from the start.
            Some(refused) if *refused.code() == SqlState::T_R_SERIALIZATION_FAILURE => {
                notes.push(format!("{} {}, so it tries again", refused.code().code(), refused.message()));
            }
            _ => return Err(error),
        }
    }
    Ok(notes)
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    db.batch_execute("CREATE TABLE show (id integer PRIMARY KEY, seats integer NOT NULL); INSERT INTO show VALUES (1, 10)")?;
    let versions: [(&str, Style, IsolationLevel); 4] = [
        ("read, then write", read_then_write, IsolationLevel::ReadCommitted),
        ("read with FOR UPDATE", lock_first, IsolationLevel::ReadCommitted),
        ("one UPDATE statement", one_statement, IsolationLevel::ReadCommitted),
        ("read, then write, REPEATABLE READ", read_then_write, IsolationLevel::RepeatableRead),
    ];
    for (label, style, level) in versions {
        //@ Each version starts with 10 seats and sells two of them.
        db.execute("UPDATE show SET seats = 10 WHERE id = 1", &[])?;
        let barrier = Barrier::new(2);
        let notes = thread::scope(|s| {
            let buyers = [s.spawn(|| buy(style, level, &barrier)), s.spawn(|| buy(style, level, &barrier))];
            buyers.map(|buyer| buyer.join().expect("a buyer stopped with a panic"))
        });
        let left: i32 = db.query_one("SELECT seats FROM show WHERE id = 1", &[])?.get(0);
        println!("{label:35} 2 sold, {left} left   {}", if left == 8 { "correct" } else { "ONE SALE WAS LOST" });
        for one in notes {
            for note in one? {
                println!("    one buyer got {note}");
            }
        }
    }
    Ok(())
}
