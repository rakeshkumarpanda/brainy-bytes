//@note Postgres builds the documents itself, so Rust only reads them. The method simple_query returns every value as text, also a column of the type jsonb.
// The same profile stored as rows in four tables and as one JSON document. We count pages and compare a change.
use postgres::{Client, NoTls, SimpleQueryMessage};
use serde_json::Value;
use std::error::Error;

type Result<T> = std::result::Result<T, Box<dyn Error>>;

const PEOPLE: i32 = 20000;
//@ Five jobs, two schools and three links for each person.
const PARTS: [(&str, i32); 3] = [("job", 5), ("school", 2), ("link", 3)];

/// The first value of the first row, as text.
fn one(db: &mut Client, sql: &str) -> Result<String> {
    for message in db.simple_query(sql)? {
        if let SimpleQueryMessage::Row(row) = message {
            return Ok(row.get(0).unwrap_or_default().to_string());
        }
    }
    Err("the query gave no row".into())
}

fn pages(db: &mut Client, sql: &str) -> Result<u64> {
    //@ We count the pages that the query touched, as in the last chapter.
    let text = one(db, &format!("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}"))?;
    let top = &serde_json::from_str::<Value>(&text)?[0]["Plan"];
    let count = |name: &str| top[name].as_u64().unwrap_or(0);
    Ok(count("Shared Hit Blocks") + count("Shared Read Blocks"))
}

fn main() -> Result<()> {
    let dsn = std::env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into());
    let mut db = Client::connect(&dsn, NoTls)?;

    db.batch_execute("CREATE TABLE person (id bigint PRIMARY KEY, name text)")?;
    db.execute("INSERT INTO person SELECT n, 'person ' || n FROM generate_series(1, $1) n", &[&PEOPLE])?;
    for (part, many) in PARTS {
        db.batch_execute(&format!(
            "CREATE TABLE {part} (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, person_id bigint, label text)"
        ))?;
        // written in the order of time, so the rows of one person end up in different pages
        let fill = format!(
            "INSERT INTO {part} (person_id, label) SELECT p, '{part} ' || k || ' at company ' || p % 100
             FROM generate_series(1, $1) k, generate_series(1, $2) p"
        );
        db.execute(&fill, &[&many, &PEOPLE])?;
        //@ The foreign keys have an index, so the comparison is fair.
        db.batch_execute(&format!("CREATE INDEX ON {part} (person_id)"))?;
    }
    db.batch_execute("CREATE TABLE profile (id bigint PRIMARY KEY, doc jsonb)")?;
    //@ The same facts, put together into one JSON document for each person.
    db.batch_execute(
        "INSERT INTO profile SELECT p.id, jsonb_build_object('name', p.name,
             'jobs',    (SELECT jsonb_agg(label) FROM job    WHERE person_id = p.id),
             'schools', (SELECT jsonb_agg(label) FROM school WHERE person_id = p.id),
             'links',   (SELECT jsonb_agg(label) FROM link   WHERE person_id = p.id)) FROM person p",
    )?;
    db.batch_execute("VACUUM ANALYZE")?;

    let who = 777;
    let mut tables = pages(&mut db, &format!("SELECT * FROM person WHERE id = {who}"))?;
    for (part, _) in PARTS {
        tables += pages(&mut db, &format!("SELECT label FROM {part} WHERE person_id = {who}"))?;
    }
    println!("whole profile from 4 tables:  {tables} pages");
    let document = format!("SELECT doc FROM profile WHERE id = {who}");
    println!("whole profile as a document:  {} pages", pages(&mut db, &document)?);
    println!("the document: {:.88} ...", one(&mut db, &document)?);

    db.batch_execute("CREATE TABLE company (id bigint PRIMARY KEY, name text)")?;
    db.batch_execute("INSERT INTO company VALUES (77, 'company 77')")?;
    //@ With a table of companies the name stands in one row.
    let a = db.execute("UPDATE company SET name = 'Lotus Labs' WHERE id = 77", &[])?;
    //@ In the documents every copy has to be found and rewritten.
    let b = db.execute(
        r#"UPDATE profile SET doc = replace(doc::text, 'company 77"', 'Lotus Labs"')::jsonb
           WHERE doc::text LIKE '%company 77"%'"#,
        &[],
    )?;
    println!("rename one company: {a} row in a company table, {b} documents when the name is copied into each profile");
    Ok(())
}
