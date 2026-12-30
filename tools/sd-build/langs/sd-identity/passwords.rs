//@note The crate argon2 has no function that finds old costs, so the program reads the costs of the stored text as Params and compares them with its own. Start it with cargo run --release, because Argon2id is many times slower in a build without optimisation.
// Passwords in Argon2id: store, check, and move an old account to the stronger form when its owner logs in.
use argon2::password_hash::{Error, PasswordHasher, PasswordVerifier, phc::PasswordHash};
use argon2::{Algorithm, Argon2, Params, Version};
use sha1::{Digest, Sha1};
use std::collections::HashMap;
use std::time::Instant;

fn hasher(memory: u32, rounds: u32, lanes: u32) -> argon2::Result<Argon2<'static>> {
    Ok(Argon2::new(Algorithm::Argon2id, Version::V0x13, Params::new(memory, rounds, lanes, Some(32))?))
}

fn hash(hasher: &Argon2, password: &str) -> Result<String, Error> {
    Ok(hasher.hash_password(password.as_bytes())?.to_string()) // the crate picks the salt
}

fn verify(stored: &str, password: &str) -> Result<bool, Error> {
    match Argon2::default().verify_password(password.as_bytes(), &PasswordHash::new(stored)?) {
        Ok(()) => Ok(true),
        Err(Error::PasswordInvalid) => Ok(false),
        Err(other) => Err(other),
    }
}

fn sha1(text: &str) -> String {
    hex::encode(Sha1::digest(text))
}

fn same(a: &str, b: &str) -> bool {
    //@ Compares without stopping at the first difference, so the time tells nothing.
    a.len() == b.len() && a.bytes().zip(b.bytes()).fold(0, |different, (x, y)| different | (x ^ y)) == 0
}

struct Users {
    hasher: Argon2<'static>,
    stored: HashMap<&'static str, String>,
}

impl Users {
    fn check(&mut self, name: &'static str, password: &str) -> Result<bool, Error> {
        let Some(stored) = self.stored.get(name) else { return Ok(false) };
        let (good, outdated) = match stored.strip_prefix("sha1$") {
            Some(old) => (same(old, &sha1(password)), true),
            None => {
                let costs = Params::try_from(&PasswordHash::new(stored)?)?;
                //@ Reads salt and costs from the stored text, hashes again and compares.
                (verify(stored, password)?, costs != *self.hasher.params()) // salt and costs stand inside the stored text
            }
        };
        if good && outdated {
            //@ The only moment in which an old entry can be made stronger.
            self.stored.insert(name, hash(&self.hasher, password)?); // now we know the password, so use the moment
            println!("   {name}: moved to the new form");
        }
        Ok(good)
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    //@ The smallest costs that OWASP recommends. Raise them until a login takes as long as you can afford.
    let strong = hasher(19 * 1024, 2, 1)?; // 19 MiB, two rounds, one lane
    let old = format!("sha1${}", sha1("tea-and-rain-7")); // how this company stored it in 2009
    let weak = hash(&hasher(8 * 1024, 1, 1)?, "river-stone-42")?;
    let mut users = Users { hasher: strong.clone(), stored: HashMap::from([("asha", old), ("ben", weak)]) };

    let text = hash(&strong, "anything")?;
    println!("the parts of a stored password: {:?}", text.split('$').skip(1).take(3).collect::<Vec<_>>());
    let (a, b) = (hash(&strong, "same")?, hash(&strong, "same")?);
    println!("the same password twice gives the same text: {} | both can be checked: {} {}", a == b, verify(&a, "same")?, verify(&b, "same")?);
    for (name, password) in [("asha", "wrong"), ("asha", "tea-and-rain-7"), ("asha", "tea-and-rain-7"), ("ben", "river-stone-42")] {
        let good = users.check(name, password)?;
        let method = users.stored[name].split('$').find(|part| !part.is_empty()).unwrap_or("nothing");
        println!("{name} -> {good} | stored as {method}");
    }

    let start = Instant::now();
    for i in 0..200_000 {
        std::hint::black_box(Sha1::digest(format!("guess{i}")));
    }
    let fast = start.elapsed().as_secs_f64() / 200_000.0;
    let start = Instant::now();
    for _ in 0..10 {
        hash(&strong, "guess")?;
    }
    let slow = start.elapsed().as_secs_f64() / 10.0;
    println!("Argon2id costs at least 10,000 times as much as SHA-1 here: {}", slow / fast > 10_000.0);
    println!("and one login still takes less than half a second: {}", slow < 0.5);
    Ok(())
}
