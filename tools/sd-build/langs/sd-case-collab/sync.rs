//@note What the server sends is an enum: the whole document, or a list of changes. So nobody can forget one of the two cases. The document travels as text between Postgres and serde_json.
//@varies serde_json writes no spaces, so the messages are a little smaller than in Python: 46 and 61 bytes for the changes in place of 50 and 67, and 99,939 bytes for the whole document in place of 100,341. The comparison is the same.
// Sync by differences on a real Postgres: a phone in a tunnel, a lost answer, and a tablet that slept too long.
use postgres::{Client, NoTls};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::{env, error::Error};

type Card = BTreeMap<String, String>; // paragraph -> text
type Res<T> = Result<T, Box<dyn Error>>;

#[derive(Serialize)]
#[serde(rename_all = "lowercase")]
enum News {
    Whole(Card),
    Changes(Vec<(String, String)>), // field and value
}

struct Server {
    db: Client,
}

impl Server {
    fn push(&mut self, change_id: &str, field: &str, value: &str) -> Res<i32> {
        let mut tx = self.db.transaction()?;
        let last: i32 = tx.query_one("SELECT last FROM doc WHERE id = 1 FOR UPDATE", &[])?.get(0);
        let old = tx.query_opt("SELECT n FROM change WHERE doc = 1 AND change_id = $1", &[&change_id])?;
        //@ A repeated change is recognised by its id and gets its old number.
        if let Some(old) = old {
            return Ok(old.get(0));
        }
        tx.execute("INSERT INTO change VALUES (1, $1, $2, $3, $4)", &[&(last + 1), &change_id, &field, &value])?;
        let set = "UPDATE doc SET last = last + 1, card = jsonb_set(card, ARRAY[$1], to_jsonb($2::text)) WHERE id = 1";
        tx.execute(set, &[&field, &value])?;
        tx.commit()?;
        Ok(last + 1)
    }

    fn pull(&mut self, have: i32) -> Res<(i32, News)> {
        let doc = self.db.query_one("SELECT last, oldest, card::text FROM doc WHERE id = 1", &[])?;
        //@ This device is too far behind, the differences no longer exist.
        if have < doc.get(1) {
            // the changes in between are gone
            return Ok((doc.get(0), News::Whole(serde_json::from_str(doc.get(2))?)));
        }
        let rows = self.db.query("SELECT field, value FROM change WHERE doc = 1 AND n > $1 ORDER BY n", &[&have])?;
        Ok((doc.get(0), News::Changes(rows.iter().map(|row| (row.get(0), row.get(1))).collect())))
    }
}

struct Edit {
    id: String,
    field: String,
    value: String,
}

struct Device {
    name: &'static str,
    card: Card,
    have: i32,
    made: u32,
    waiting: Vec<Edit>,
}

impl Device {
    fn new(name: &'static str, start: &Card) -> Self {
        Device { name, card: start.clone(), have: 0, made: 0, waiting: vec![] }
    }

    fn edit(&mut self, field: &str, value: &str) {
        self.made += 1;
        self.card.insert(field.into(), value.into());
        self.waiting.push(Edit { id: format!("{}-{}", self.name, self.made), field: field.into(), value: value.into() });
    }

    fn sync(&mut self, server: &mut Server, answer_lost: bool) -> Res<()> {
        let (last, news) = server.pull(self.have)?;
        let bytes = json_size(last, &news)?;
        let (kind, fields) = match news {
            News::Whole(card) => ("the whole document".to_string(), card.into_iter().collect()),
            News::Changes(changes) => (format!("{} changes", changes.len()), changes),
        };
        for (field, value) in fields {
            //@ News about a field that I have changed myself are not shown.
            if !self.waiting.iter().any(|edit| edit.field == field) {
                self.card.insert(field, value); // my own change comes later and wins
            }
        }
        self.have = last;
        while let Some(edit) = self.waiting.first() {
            let n = server.push(&edit.id, &edit.field, &edit.value)?;
            //@ The change is saved, but the phone does not know it and keeps it in its list.
            if answer_lost {
                println!("  {}: sent {}, saved as {n}, and the answer is lost", self.name, edit.field);
                return Ok(());
            }
            self.waiting.remove(0);
            // otherwise somebody wrote in between: ask again
            if n == self.have + 1 {
                self.have = n;
            }
        }
        println!("  {}: got {kind}, {} bytes, has up to {}", self.name, thousands(bytes), self.have);
        Ok(())
    }
}

/// The length of a message such as {"last":3,"changes":[["p1","from the phone"]]}
fn json_size(last: i32, news: &News) -> Res<usize> {
    let mut message = json!(news);
    message["last"] = Value::from(last);
    Ok(message.to_string().len())
}

/// writes 99939 as 99,939.
fn thousands(n: usize) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() -> Res<()> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    let mut server = Server { db: Client::connect(&dsn, NoTls)? };
    server.db.batch_execute(
        "CREATE TABLE doc (id int PRIMARY KEY, last int, oldest int, card jsonb);
         CREATE TABLE change (doc int, n int, change_id text, field text, value text,
                              PRIMARY KEY (doc, n), UNIQUE (doc, change_id))",
    )?;
    let start: Card = (1..=200).map(|i| (format!("p{i}"), "x".repeat(500))).collect(); // 200 paragraphs of 500 letters
    server.db.execute("INSERT INTO doc VALUES (1, 0, 0, $1::text::jsonb)", &[&serde_json::to_string(&start)?])?;

    let mut phone = Device::new("phone", &start);
    let mut laptop = Device::new("laptop", &start);
    let mut tablet = Device::new("tablet", &start);
    println!("the phone is in a tunnel, both edit");
    phone.edit("p1", "from the phone");
    phone.edit("p7", "seven");
    for (field, value) in [("p1", "from the laptop"), ("p2", "two"), ("p3", "three")] {
        laptop.edit(field, value);
    }
    laptop.sync(&mut server, false)?;
    println!("the phone comes out, and its first answer is lost");
    phone.sync(&mut server, true)?;
    phone.sync(&mut server, false)?;
    laptop.sync(&mut server, false)?;
    println!("  same document: {} and p1 is {:?}", phone.card == laptop.card, phone.card["p1"]);
    println!("  changes stored: {} for 5 edits", server.db.query("SELECT n FROM change", &[])?.len());
    println!("old changes are thrown away, then the tablet wakes up");
    //@ The server may forget changes, because the current document contains them.
    server.db.batch_execute("DELETE FROM change WHERE n <= 4; UPDATE doc SET oldest = 4")?;
    tablet.sync(&mut server, false)?;
    println!("  same document: {}", tablet.card == laptop.card);
    Ok(())
}
