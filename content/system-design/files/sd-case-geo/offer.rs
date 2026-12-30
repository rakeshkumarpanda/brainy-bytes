// 8.5 Design nearby search and ride hailing
// Program "offer" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres in it.
// Save the file as src/main.rs and run it with cargo run.

// Twenty riders want a car in the same second. Two ways to give out drivers, on a real Postgres.
use postgres::{Client, Error, NoTls};
use std::collections::HashMap;
use std::sync::Barrier;
use std::time::Duration;
use std::{env, thread};

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Client::connect(&dsn, NoTls)
}

fn look_then_write(con: &mut Client, rider: i32) -> Result<i32, Error> {
    let id: i32 = con.query_one("SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1", &[])?.get(0);
    thread::sleep(Duration::from_millis(50)); // the app thinks for a moment
    con.execute("UPDATE driver SET state = 'offered', rider = $1 WHERE id = $2", &[&rider, &id])?;
    Ok(id)
}

fn claim(con: &mut Client, rider: i32) -> Result<i32, Error> {
    let taken = con.query_one(
        "UPDATE driver SET state = 'offered', rider = $1
         WHERE id = (SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1 FOR UPDATE SKIP LOCKED)
         RETURNING id",
        &[&rider],
    )?;
    Ok(taken.get(0))
}

type Way = fn(&mut Client, i32) -> Result<i32, Error>;

fn rush(db: &mut Client, name: &str, way: Way) -> Result<(), Error> {
    db.batch_execute(
        "TRUNCATE driver;
         INSERT INTO driver SELECT n, n * 0.1, 'free' FROM generate_series(1, 30) n",
    )?;
    let mut lines = (0..20).map(|_| connect()).collect::<Result<Vec<_>, _>>()?;
    let together = Barrier::new(20);
    let got: Vec<i32> = thread::scope(|scope| {
        let one = |(i, con)| {
            let together = &together;
            scope.spawn(move || {
                together.wait();
                way(con, i)
            })
        };
        let people: Vec<_> = (1..).zip(&mut lines).map(one).collect();
        people.into_iter().map(|p| p.join().expect("a rider stopped in a panic")).collect::<Result<_, _>>()
    })?;
    // driver -> how often he was promised
    let mut promises: HashMap<i32, u32> = HashMap::new();
    for id in got {
        *promises.entry(id).or_default() += 1;
    }
    let busiest = promises.values().max().unwrap_or(&0);
    println!("{name:16} 20 riders were promised {} different drivers, the busiest got {busiest} promises", promises.len());
    Ok(())
}

fn main() -> Result<(), Error> {
    let mut db = connect()?;
    db.batch_execute("CREATE TABLE driver (id int PRIMARY KEY, km float8, state text NOT NULL, rider int)")?;
    rush(&mut db, "look_then_write", look_then_write)?;
    rush(&mut db, "claim", claim)?;
    let accept = "UPDATE driver SET state = 'on trip' WHERE id = 1 AND state = 'offered'";
    let (row, again) = (db.execute(accept, &[])?, db.execute(accept, &[])?);
    println!("driver 1 accepts: {row} row changed. The phone sends it again: {again} rows changed");
    Ok(())
}
