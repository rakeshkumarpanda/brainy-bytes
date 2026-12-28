//@note The random numbers come from the crate rand, and WeightedIndex chooses with weights as random.choices does in Python. The method copy_in opens a COPY and takes the rows as lines of text.
//@varies The random numbers of Rust are others than those of Python, so the counts differ a little and the conclusions are the same.
// The read path on a real Postgres and a real Redis: how many questions reach the database?
use postgres::NoTls;
use rand::distr::{Distribution, weighted::WeightedIndex};
use rand::{RngExt, SeedableRng, rngs::StdRng};
use redis::Commands;
use sha2::{Digest, Sha256};
use std::collections::HashSet;
use std::io::Write;
use std::{env, error::Error};

const LETTERS: &[u8; 62] = b"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

fn random_code(random: &mut StdRng) -> String {
    (0..7).map(|_| char::from(LETTERS[random.random_range(0..62)])).collect()
}

/// A Bloom filter: ten bits for each link, seven marks.
struct Bloom {
    bits: Vec<bool>,
}

impl Bloom {
    fn places(&self, code: &str) -> [usize; 7] {
        let hash = Sha256::digest(code);
        let number = |i: usize| u32::from_be_bytes([hash[i], hash[i + 1], hash[i + 2], hash[i + 3]]);
        std::array::from_fn(|i| number(i * 4) as usize % self.bits.len())
    }

    fn add(&mut self, code: &str) {
        for p in self.places(code) {
            self.bits[p] = true;
        }
    }

    fn may_contain(&self, code: &str) -> bool {
        self.places(code).iter().all(|&p| self.bits[p])
    }
}

struct Shortener {
    db: postgres::Client,
    cache: redis::Connection,
    bloom: Bloom,
    asked: usize,
}

impl Shortener {
    fn find(&mut self, code: &str) -> Result<Option<String>, postgres::Error> {
        self.asked += 1;
        Ok(self.db.query_opt("SELECT target FROM link WHERE code = $1", &[&code])?.map(|row| row.get(0)))
    }

    fn resolve(&mut self, code: &str, use_bloom: bool) -> Result<Option<String>, Box<dyn Error>> {
        if use_bloom && !self.bloom.may_contain(code) {
            return Ok(None); // surely never given out
        }
        let key = format!("l:{code}");
        let known: Option<String> = self.cache.get(&key)?;
        if let Some(target) = known {
            //@ We stored an empty text for a code that does not exist.
            return Ok(Some(target).filter(|t| !t.is_empty())); // an empty text means: we know that it does not exist
        }
        let target = self.find(code)?;
        //@ Real links stay for an hour, the answer no only for 30 seconds, because the code may be given out soon.
        let keep = if target.is_some() { 3600 } else { 30 };
        let () = self.cache.set_ex(&key, target.as_deref().unwrap_or(""), keep)?;
        Ok(target)
    }

    fn play(&mut self, name: &str, clicks: &[String], use_bloom: bool) -> Result<(), Box<dyn Error>> {
        self.asked = 0;
        for code in clicks {
            self.resolve(code, use_bloom)?;
        }
        println!("{name:44} {:>6} clicks, {:>5} questions to Postgres", thousands(clicks.len()), thousands(self.asked));
        Ok(())
    }
}

/// Writes 30000 as 30,000.
fn thousands(n: usize) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() -> Result<(), Box<dyn Error>> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    let mut db = postgres::Client::connect(&dsn, NoTls)?;
    let cache = redis::Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?.get_connection()?;
    let mut random = StdRng::seed_from_u64(4);
    let codes: Vec<String> = (0..5000).map(|_| random_code(&mut random)).collect();
    db.batch_execute("CREATE TABLE link (code text PRIMARY KEY, target text NOT NULL)")?;
    let mut copy = db.copy_in("COPY link FROM STDIN")?;
    for code in &codes {
        writeln!(copy, "{code}\thttps://example.com/{code}")?;
    }
    copy.finish()?;
    //@ Ten bits for each link, as in the chapter on counting and checking at scale.
    let mut bloom = Bloom { bits: vec![false; 10 * codes.len()] };
    codes.iter().for_each(|code| bloom.add(code));
    let mut service = Shortener { db, cache, bloom, asked: 0 };

    //@ The link on place 1 is clicked twice as often as place 2 and ten times as often as place 10.
    let places = WeightedIndex::new((1..=codes.len()).map(|rank| 1.0 / rank as f64))?;
    let people: Vec<String> = (0..30_000).map(|_| codes[places.sample(&mut random)].clone()).collect();
    let top: HashSet<&String> = codes[..50].iter().collect();
    let on_top = people.iter().filter(|code| top.contains(code)).count();
    println!("the 50 most popular of 5,000 links get {:.0}% of the clicks", 100.0 * on_top as f64 / people.len() as f64);
    service.play("people, cache empty at the start", &people, false)?;
    service.play("the same people again, cache warm", &people, false)?;
    service.play("a robot repeats one code that does not exist", &vec!["AAAAAAA".to_string(); 3000], false)?;
    let robot: Vec<String> = (0..3000).map(|_| random_code(&mut random)).collect();
    service.play("a robot tries 3,000 different codes", &robot, false)?;
    let () = service.cache.flushdb()?;
    service.play("the same robot, with a Bloom filter in front", &robot, true)
}
