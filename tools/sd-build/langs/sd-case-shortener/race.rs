//@note Two clients of the crate postgres stand for the two servers. The method query_opt gives an Option, and it is None for the server whose INSERT did nothing.
// Two servers throw the same code at the same moment. First without a rule in the database, then with one.
use postgres::{Client, Error, NoTls};
use std::env;

fn connect() -> Result<Client, Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    Client::connect(&dsn, NoTls)
}

//@ The look that seems so careful.
fn is_free(db: &mut Client, code: &str) -> Result<bool, Error> {
    Ok(db.query_opt("SELECT 1 FROM link WHERE code = $1", &[&code])?.is_none())
}

//@ If the code is taken, do nothing. RETURNING gives a row only to the winner.
const CLAIM: &str = "INSERT INTO link VALUES ($1, $2, $3) ON CONFLICT (code) DO NOTHING RETURNING code";

/// Gives the code and the number of tries, or None if every code was taken.
fn shorten<'a>(db: &mut Client, codes: &[&'a str], target: &str, owner: &str) -> Result<Option<(&'a str, usize)>, Error> {
    //@ Whoever got no row takes the next code and tries again.
    for (i, code) in codes.iter().enumerate() {
        if db.query_opt(CLAIM, &[code, &target, &owner])?.is_some() {
            return Ok(Some((code, i + 1)));
        }
    }
    Ok(None)
}

fn main() -> Result<(), Error> {
    let (mut one, mut two) = (connect()?, connect()?);
    one.batch_execute("CREATE TABLE link (code text NOT NULL, target text NOT NULL, owner text NOT NULL)")?;
    println!("look first, then write");
    //@ Both servers look before either of them writes.
    let (free_one, free_two) = (is_free(&mut one, "aZ3kQ7x")?, is_free(&mut two, "aZ3kQ7x")?);
    println!("  server 1 sees it free: {free_one}   server 2 sees it free: {free_two}");
    one.batch_execute("INSERT INTO link VALUES ('aZ3kQ7x', 'https://cats.example', 'asha')")?;
    two.batch_execute("INSERT INTO link VALUES ('aZ3kQ7x', 'https://dogs.example', 'ben')")?;
    println!("  rows with this code: {}", one.query("SELECT code FROM link", &[])?.len());

    one.batch_execute("TRUNCATE link")?;
    //@ From now on the table itself refuses a second row with the same code.
    one.batch_execute("ALTER TABLE link ADD PRIMARY KEY (code)")?;
    println!("write, and let the key decide");
    if let Some((code, tries)) = shorten(&mut one, &["aZ3kQ7x"], "https://cats.example", "asha")? {
        println!("  asha gets {code} {tries} try");
    }
    if let Some((code, tries)) = shorten(&mut two, &["aZ3kQ7x", "m08TfWc"], "https://dogs.example", "ben")? {
        println!("  ben gets  {code} {tries} tries");
    }
    for row in one.query("SELECT code, target, owner FROM link ORDER BY owner", &[])? {
        let (code, target, owner): (&str, &str, &str) = (row.get(0), row.get(1), row.get(2));
        println!("  row: {code} {target} {owner}");
    }
    Ok(())
}
