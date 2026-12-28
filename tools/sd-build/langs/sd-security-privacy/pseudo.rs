//@note The hash and the token with a key come from the crates sha2 and hmac, and the patterns from the crate regex.
// Is a hashed phone number still a phone number? And what does a secret key change?
use hmac::{Hmac, KeyInit, Mac};
use regex::Regex;
use sha2::{Digest, Sha256};
use std::error::Error;
use std::time::{Duration, Instant};

//@ A plain hash. Everybody can compute it.
fn plain_hash(phone: &str) -> String {
    hex::encode(&Sha256::digest(phone)[..8])
}

//@ The key makes the difference. It must not lie in the same database.
fn token(key: &[u8; 32], phone: &str, purpose: &str) -> String {
    //@ The purpose goes in as well, so each use gets its own tokens.
    let mac = Hmac::<Sha256>::new_from_slice(key).expect("a key of any length is fine");
    hex::encode(&mac.chain_update(format!("{purpose}:{phone}")).finalize().into_bytes()[..8])
}

/// Tries all possible endings of the number until the hash is the wanted one.
fn search(wanted: &str) -> Option<String> {
    //@ All 100,000 possible endings are tried.
    (0..100_000).map(|i| format!("+91 98765 {i:05}")).find(|phone| plain_hash(phone) == wanted)
}

fn main() -> Result<(), Box<dyn Error>> {
    let key: [u8; 32] = rand::random(); // kept in the key service, not beside the data
    let customer = "+91 98765 43210";
    let start = Instant::now();
    let found = search(&plain_hash(customer)).is_some_and(|phone| phone == customer);
    let quick = start.elapsed() < Duration::from_secs(1);
    println!("plain hash, last five digits unknown: found again: {found} | under one second: {quick}");
    let (stats, support) = (token(&key, customer, "stats"), token(&key, customer, "support"));
    //@ The same search against a token with a key.
    println!("with a secret key, the same search finds it: {}", search(&stats).is_some());
    println!("same person, same purpose, same token: {}", stats == token(&key, customer, "stats"));
    println!("same person, two purposes, same token: {}", stats == support);

    //@ Simple patterns for the log.
    let rules = [(Regex::new(r"[\w.+-]+@[\w-]+\.[\w.]+")?, "<email>"), (Regex::new(r"\+\d[\d ]{8,}\d")?, "<phone>")];
    for line in ["order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17", "note: Asha lives above the bakery"] {
        let clean = rules.iter().fold(line.to_string(), |text, (pattern, name)| pattern.replace_all(&text, *name).into_owned());
        println!("log: {clean}");
    }
    Ok(())
}
