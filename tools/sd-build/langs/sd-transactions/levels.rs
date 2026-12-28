//@note The crate postgres opens no transaction by itself, so every accident begins with BEGIN on both connections. The question mark hands an error up to the function result, which looks at its number.
// Five accidents, played at all levels on a real Postgres. Which ones are possible, and what stops the others?
use postgres::error::SqlState;
use postgres::{Client, Error, NoTls};
use std::env;

const LEVELS: [&str; 4] = ["READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"];
const ASHA: &str = "SELECT money FROM account WHERE name = 'asha'";
const COUNT: &str = "SELECT count(*)::int FROM account";
const TOTAL: &str = "SELECT sum(money)::int FROM account";

type Accident = fn(&mut Client, &mut Client) -> Result<bool, Error>;

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Client::connect(&dsn, NoTls)
}

fn number(c: &mut Client, sql: &str) -> Result<i32, Error> {
    Ok(c.query_one(sql, &[])?.get(0))
}

fn set_money(c: &mut Client, money: i32) -> Result<(), Error> {
    c.execute("UPDATE account SET money = $1 WHERE name = 'asha'", &[&money])?;
    Ok(())
}

//@ Each accident is a small play with two actors. It returns true if the accident happened.
fn dirty_read(a: &mut Client, b: &mut Client) -> Result<bool, Error> {
    set_money(a, 0)?;
    let seen = number(b, ASHA)?;
    a.batch_execute("ROLLBACK")?;
    Ok(seen == 0)
}

fn second_look(a: &mut Client, b: &mut Client) -> Result<bool, Error> {
    let first = number(b, ASHA)?;
    set_money(a, 50)?;
    a.batch_execute("COMMIT")?;
    Ok(number(b, ASHA)? != first)
}

fn phantom(a: &mut Client, b: &mut Client) -> Result<bool, Error> {
    let first = number(b, COUNT)?;
    a.batch_execute("INSERT INTO account VALUES ('chen', 10)")?;
    a.batch_execute("COMMIT")?;
    Ok(number(b, COUNT)? != first)
}

fn lost_update(a: &mut Client, b: &mut Client) -> Result<bool, Error> {
    let (x, y) = (number(a, ASHA)?, number(b, ASHA)?);
    set_money(a, x + 10)?;
    a.batch_execute("COMMIT")?;
    set_money(b, y + 10)?;
    b.batch_execute("COMMIT")?;
    Ok(number(a, ASHA)? != 120)
}

/// Rule: both accounts together never below 0. Each one checks the sum and then takes 150 from its own account.
//@ Each one checks a sum and changes only its own row.
fn write_skew(a: &mut Client, b: &mut Client) -> Result<bool, Error> {
    let (fine_a, fine_b) = (number(a, TOTAL)? >= 150, number(b, TOTAL)? >= 150);
    if fine_a {
        a.batch_execute("UPDATE account SET money = money - 150 WHERE name = 'asha'")?;
    }
    if fine_b {
        b.batch_execute("UPDATE account SET money = money - 150 WHERE name = 'bilal'")?;
    }
    a.batch_execute("COMMIT")?;
    b.batch_execute("COMMIT")?;
    Ok(number(a, TOTAL)? < 0)
}

fn result(accident: Accident, level: &str) -> Result<&'static str, Error> {
    let (mut a, mut b) = (connect()?, connect()?);
    for c in [&mut a, &mut b] {
        //@ All transactions of this connection run at this level.
        c.batch_execute(&format!("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL {level}"))?;
        c.batch_execute("BEGIN")?;
    }
    match accident(&mut a, &mut b) {
        Ok(true) => Ok("happens"),
        Ok(false) => Ok("no"),
        //@ The error 40001. The database refuses in order to protect you.
        Err(e) if e.code() == Some(&SqlState::T_R_SERIALIZATION_FAILURE) => Ok("refused"),
        Err(e) => Err(e),
    }
}

fn main() -> Result<(), Error> {
    let accidents: [(&str, Accident); 5] = [
        ("dirty_read", dirty_read),
        ("second_look", second_look),
        ("phantom", phantom),
        ("lost_update", lost_update),
        ("write_skew", write_skew),
    ];
    let mut setup = connect()?;
    println!("{:17}{}", "", accidents.map(|(name, _)| format!("{name:>13}")).concat());
    for level in LEVELS {
        let mut row = String::new();
        for (_, accident) in accidents {
            setup.batch_execute(
                "DROP TABLE IF EXISTS account;
                 CREATE TABLE account (name text PRIMARY KEY, money int);
                 INSERT INTO account VALUES ('asha', 100), ('bilal', 100)",
            )?;
            row += &format!("{:>13}", result(accident, level)?);
        }
        println!("{level:17}{row}");
    }
    Ok(())
}
