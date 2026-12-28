//@note The default of the crate argon2 is Argon2id with 19 MiB, two rounds and one lane, so nothing has to be named. Start the program with cargo run --release, because Argon2id is many times slower in a build without optimisation.
// A login that does not talk too much. Unknown names cost the same time, and guesses are counted for each account and address.
use argon2::Argon2;
use argon2::password_hash::{self, PasswordHasher, PasswordVerifier, phc::PasswordHash};
use redis::{Commands, Connection};
use std::collections::HashMap;
use std::{env, error::Error, time::Instant};

const SAME: &str = "Name or password is wrong.";

fn hash(password: &str) -> password_hash::Result<String> {
    Ok(Argon2::default().hash_password(password.as_bytes())?.to_string())
}

fn verify(stored: &str, password: &str) -> password_hash::Result<bool> {
    match Argon2::default().verify_password(password.as_bytes(), &PasswordHash::new(stored)?) {
        Ok(()) => Ok(true),
        Err(password_hash::Error::PasswordInvalid) => Ok(false),
        Err(other) => Err(other),
    }
}

struct Door {
    r: Connection,
    users: HashMap<&'static str, String>,
    nobody: String,
}

type Answer = (u16, &'static str);

impl Door {
    fn count(&mut self, key: &str) -> redis::RedisResult<u32> {
        Ok(self.r.get::<_, Option<u32>>(key)?.unwrap_or(0))
    }

    fn failure(&mut self, key: &str, seconds: i64) -> redis::RedisResult<()> {
        let n: u32 = self.r.incr(key, 1)?;
        if n == 1 {
            //@ The first failure starts a clock of 15 minutes. After that, the counter is gone.
            self.r.expire::<_, ()>(key, seconds)?; // the count forgets itself
        }
        Ok(())
    }

    fn login(&mut self, name: &str, password: &str, address: &str) -> Result<Answer, Box<dyn Error>> {
        let (pair, from) = (format!("fail:{name}:{address}"), format!("fail:from:{address}"));
        //@ Look at both counters before the expensive hash, so that guessing does not cost you computing time.
        if self.count(&pair)? >= 5 || self.count(&from)? >= 20 {
            return Ok((429, "Too many tries. Please wait a few minutes."));
        }
        let stored = self.users.get(name).unwrap_or(&self.nobody); // unknown names are checked against nobody's password
        //@ Even if somebody finds the password of nobody, nobody has no account.
        let good = verify(stored, password)? && self.users.contains_key(name);
        if !good {
            self.failure(&pair, 900)?;
            self.failure(&from, 900)?;
            return Ok((401, SAME));
        }
        self.r.del::<_, ()>(&pair)?;
        Ok((200, "Welcome."))
    }

    fn seconds(&mut self, name: &str) -> Result<f64, Box<dyn Error>> {
        let start = Instant::now();
        for i in 0..5 {
            self.login(name, "wrong", &format!("test-{name}-{i}"))?;
        }
        Ok(start.elapsed().as_secs_f64())
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut door = Door {
        r: redis::Client::open(url)?.get_connection()?,
        users: HashMap::from([("asha", hash("tea-and-rain-7")?)]),
        //@ A hash for all names that do not exist. It costs as much as a real check.
        nobody: hash("a password that belongs to nobody")?,
    };
    let show = |what: &str, (status, words): Answer| println!("{what} {status} {words}");

    show("right password:   ", door.login("asha", "tea-and-rain-7", "203.0.113.5")?);
    show("wrong password:   ", door.login("asha", "nope", "203.0.113.5")?);
    show("unknown name:     ", door.login("zoe", "nope", "203.0.113.5")?);
    let ratio = door.seconds("asha")? / door.seconds("zoe")?;
    println!("the times differ by less than half: {}", 0.5 < ratio && ratio < 2.0);

    let mut answers = vec![];
    for i in 0..7 {
        answers.push(door.login("asha", &format!("guess {i}"), "198.51.100.9")?.0);
    }
    println!("seven guesses from one address: {answers:?}");
    show("Asha herself, from her own home:", door.login("asha", "tea-and-rain-7", "203.0.113.5")?);

    let (mut refused, mut stopped) = (0, 0);
    for i in 0..22 {
        match door.login(&format!("user{i}"), "sunshine", "198.51.100.77")?.0 {
            401 => refused += 1,
            _ => stopped += 1,
        }
    }
    println!("one password, 22 names, one address: {refused} refused, {stopped} stopped");
    Ok(())
}
