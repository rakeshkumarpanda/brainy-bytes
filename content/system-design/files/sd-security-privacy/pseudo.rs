// 7.8 Security and privacy architecture
// Program "pseudo" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add hex hmac rand regex sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// Is a hashed phone number still a phone number? And what does a secret key change?
use hmac::{Hmac, KeyInit, Mac};
use regex::Regex;
use sha2::{Digest, Sha256};
use std::error::Error;
use std::time::{Duration, Instant};

fn plain_hash(phone: &str) -> String {
    hex::encode(&Sha256::digest(phone)[..8])
}

fn token(key: &[u8; 32], phone: &str, purpose: &str) -> String {
    let mac = Hmac::<Sha256>::new_from_slice(key).expect("a key of any length is fine");
    hex::encode(&mac.chain_update(format!("{purpose}:{phone}")).finalize().into_bytes()[..8])
}

/// Tries all possible endings of the number until the hash is the wanted one.
fn search(wanted: &str) -> Option<String> {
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
    println!("with a secret key, the same search finds it: {}", search(&stats).is_some());
    println!("same person, same purpose, same token: {}", stats == token(&key, customer, "stats"));
    println!("same person, two purposes, same token: {}", stats == support);

    let rules = [(Regex::new(r"[\w.+-]+@[\w-]+\.[\w.]+")?, "<email>"), (Regex::new(r"\+\d[\d ]{8,}\d")?, "<phone>")];
    for line in ["order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17", "note: Asha lives above the bakery"] {
        let clean = rules.iter().fold(line.to_string(), |text, (pattern, name)| pattern.replace_all(&text, *name).into_owned());
        println!("log: {clean}");
    }
    Ok(())
}
