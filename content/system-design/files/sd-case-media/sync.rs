// 8.8 Design video streaming and file sync
// Program "sync" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add hex postgres rand serde_json sha2 and cargo add serde --features derive in it.
// Save the file as src/main.rs and run it with cargo run.

// Two laptops share a folder. The server keeps blocks by their fingerprint, and a list of files with numbers.
use postgres::{Client, NoTls};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, error::Error, thread};

const BLOCK: usize = 4096;
type Res<T> = Result<T, Box<dyn Error>>;

#[derive(Serialize, Deserialize)]
struct Commit {
    path: String,
    blocks: Vec<String>,
    parent: i64,
}

#[derive(Serialize, Deserialize)]
enum Answer {
    Need(Vec<String>),
    Number(i64),
    Conflict,
}

#[derive(Serialize, Deserialize)]
struct Change {
    path: String,
    number: i64,
    blocks: Vec<String>,
}

fn sha256(data: &[u8]) -> String {
    hex::encode(Sha256::digest(data))
}

fn commit(db: &mut Client, c: &Commit) -> Res<Answer> {
    let rows = db.query("SELECT hash FROM block WHERE hash = ANY($1)", &[&c.blocks])?;
    let mut have: HashSet<String> = rows.iter().map(|row| row.get(0)).collect();
    let need: Vec<String> = c.blocks.iter().filter(|hash| have.insert(hash.to_string())).cloned().collect();
    if !need.is_empty() {
        return Ok(Answer::Need(need));
    }
    let row = if c.parent == 0 {
        // a new file
        let sql = "INSERT INTO file VALUES ($1, nextval('journal'), $2) ON CONFLICT DO NOTHING RETURNING number";
        db.query_opt(sql, &[&c.path, &c.blocks])?
    } else {
        let sql = "UPDATE file SET blocks = $1, number = nextval('journal') WHERE path = $2 AND number = $3 RETURNING number";
        db.query_opt(sql, &[&c.blocks, &c.path, &c.parent])?
    };
    Ok(row.map_or(Answer::Conflict, |row| Answer::Number(row.get(0)))) // no row: somebody was faster
}

fn changes(db: &mut Client, after: i64) -> Res<Vec<Change>> {
    let rows = db.query("SELECT path, number, blocks FROM file WHERE number > $1 ORDER BY number", &[&after])?;
    Ok(rows.iter().map(|row| Change { path: row.get(0), number: row.get(1), blocks: row.get(2) }).collect())
}

fn answer(db: &mut Client, path: &str, data: &[u8]) -> Res<Vec<u8>> {
    match path {
        "/commit" => Ok(serde_json::to_vec(&commit(db, &serde_json::from_slice(data)?)?)?),
        "/changes" => Ok(serde_json::to_vec(&changes(db, serde_json::from_slice(data)?)?)?),
        "/block" => {
            db.execute("INSERT INTO block VALUES ($1, $2) ON CONFLICT DO NOTHING", &[&sha256(data), &data])?;
            Ok(vec![])
        }
        _ => {
            let hash = path.strip_prefix("/block/").ok_or("no such path")?;
            Ok(db.query_one("SELECT data FROM block WHERE hash = $1", &[&hash])?.get(0))
        }
    }
}

/// Reads one request or one answer: its first line and its body.
fn read_message(line: &TcpStream) -> Res<(String, Vec<u8>)> {
    let mut reader = BufReader::new(line);
    let (mut first, mut length) = (String::new(), 0);
    reader.read_line(&mut first)?;
    loop {
        let mut header = String::new();
        reader.read_line(&mut header)?;
        if header.trim().is_empty() {
            break;
        }
        if let Some(value) = header.strip_prefix("Content-Length: ") {
            length = value.trim().parse()?;
        }
    }
    let mut body = vec![0; length];
    reader.read_exact(&mut body)?;
    Ok((first, body))
}

fn serve(db: &mut Client, mut line: TcpStream) -> Res<()> {
    let (first, data) = read_message(&line)?;
    let path = first.split(' ').nth(1).unwrap_or("/");
    let (status, body) = match answer(db, path, &data) {
        Ok(body) => ("200 OK", body),
        Err(e) => ("500 Internal Server Error", e.to_string().into_bytes()),
    };
    write!(line, "HTTP/1.1 {status}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", body.len())?;
    line.write_all(&body)?;
    Ok(())
}

struct Laptop {
    name: &'static str,
    port: u16,
    disk: BTreeMap<String, Vec<u8>>,
    synced: HashMap<String, i64>,    // path -> the version that both sides agreed on
    store: HashMap<String, Vec<u8>>, // hash -> block
    seen: i64,
}

impl Laptop {
    fn new(name: &'static str, port: u16) -> Self {
        Laptop { name, port, disk: BTreeMap::new(), synced: HashMap::new(), store: HashMap::new(), seen: 0 }
    }

    fn call(&self, path: &str, data: &[u8]) -> Res<Vec<u8>> {
        let mut line = TcpStream::connect(("127.0.0.1", self.port))?;
        write!(line, "POST {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: {}\r\n\r\n", data.len())?;
        line.write_all(data)?;
        let (first, body) = read_message(&line)?;
        if first.contains(" 200 ") { Ok(body) } else { Err(String::from_utf8_lossy(&body).into()) }
    }

    fn ask<T: DeserializeOwned>(&self, path: &str, question: &impl Serialize) -> Res<T> {
        Ok(serde_json::from_slice(&self.call(path, &serde_json::to_vec(question)?)?)?)
    }

    fn cut(&mut self, path: &str) -> Vec<String> {
        let mut hashes = Vec::new();
        for part in self.disk[path].chunks(BLOCK) {
            let hash = sha256(part);
            self.store.insert(hash.clone(), part.to_vec());
            hashes.push(hash);
        }
        hashes
    }

    fn up(&mut self, path: &str) -> Res<()> {
        let parent = self.synced.get(path).copied().unwrap_or(0);
        let question = Commit { path: path.into(), blocks: self.cut(path), parent };
        let mut sent = 0;
        loop {
            match self.ask("/commit", &question)? {
                Answer::Need(hashes) => {
                    for hash in &hashes {
                        self.call("/block", &self.store[hash])?;
                        sent += 1;
                    }
                }
                Answer::Conflict => {
                    let copy = path.replace('.', &format!(" (copy of {}).", self.name));
                    let data = self.disk.remove(path).unwrap_or_default();
                    self.disk.insert(copy.clone(), data);
                    println!("  {}: somebody was faster, my version becomes '{copy}'", self.name);
                    return self.up(&copy);
                }
                Answer::Number(number) => {
                    self.synced.insert(path.into(), number);
                    println!("  {} up   {path}: {} blocks, {sent} sent, number {number}", self.name, question.blocks.len());
                    return Ok(());
                }
            }
        }
    }

    fn down(&mut self) -> Res<()> {
        for Change { path, number, blocks } in self.ask::<Vec<Change>>("/changes", &self.seen)? {
            self.seen = number;
            if self.synced.get(&path) == Some(&number) {
                continue;
            }
            let (mut fetched, mut data) = (0, Vec::new());
            for hash in blocks {
                if !self.store.contains_key(&hash) {
                    let part = self.call(&format!("/block/{hash}"), b"")?;
                    self.store.insert(hash.clone(), part);
                    fetched += 1;
                }
                data.extend(&self.store[&hash]);
            }
            println!("  {} down {path}: {fetched} blocks fetched, number {number}", self.name);
            self.disk.insert(path.clone(), data);
            self.synced.insert(path, number);
        }
        Ok(())
    }
}

fn main() -> Res<()> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let mut db = Client::connect(&dsn, NoTls)?;
    db.batch_execute(
        "CREATE TABLE block (hash text PRIMARY KEY, data bytea NOT NULL);
         CREATE TABLE file (path text PRIMARY KEY, number bigint NOT NULL, blocks text[] NOT NULL);
         CREATE SEQUENCE journal",
    )?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            if let Err(e) = serve(&mut db, line) {
                eprintln!("{e}");
            }
        }
    });
    let (mut asha, mut bela) = (Laptop::new("asha", port), Laptop::new("bela", port));
    let mut text: Vec<u8> = (0..40_000).map(|_| rand::random()).collect();
    let plan = "plan.doc";

    println!("a new file");
    asha.disk.insert(plan.into(), text.clone());
    asha.up(plan)?;
    bela.down()?;
    println!("one word changed");
    text[9000..9005].copy_from_slice(b"hello");
    asha.disk.insert(plan.into(), text.clone());
    asha.up(plan)?;
    bela.down()?;
    println!("a copy of the file");
    bela.disk.insert("old.doc".into(), bela.disk[plan].clone());
    bela.up("old.doc")?;
    println!("both change it while they are offline");
    asha.disk.insert(plan.into(), [&text[..], b"from asha"].concat());
    bela.disk.insert(plan.into(), [&text[..], b"from bela"].concat());
    asha.up(plan)?;
    bela.up(plan)?;
    bela.down()?;
    asha.down()?;
    println!("  equal: {} {:?}", asha.disk == bela.disk, asha.disk.keys());
    println!("one letter put in at the front");
    asha.disk.insert(plan.into(), [b"X", &asha.disk[plan][..]].concat());
    asha.up(plan)?;
    Ok(())
}
