// 2.3 CDNs and the edge
// Program "keys" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 keys.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The same picture under five addresses. A good cache key treats them as one.
use std::collections::HashSet;

const IGNORE: [&str; 4] = ["utm_source", "utm_medium", "fbclid", "session"];

fn key(url: &str) -> String {
    let (_, rest) = url.split_once("://").unwrap_or(("", url));
    let (address, query) = rest.split_once('?').unwrap_or((rest, ""));
    let (host, path) = address.split_once('/').unwrap_or((address, ""));
    let ignored = |pair: &str| pair.split_once('=').is_none_or(|(name, _)| IGNORE.contains(&name));
    let mut kept: Vec<&str> = query.split('&').filter(|pair| !ignored(pair)).collect();
    kept.sort();
    let mark = if kept.is_empty() { "" } else { "?" };
    format!("{}/{path}{mark}{}", host.to_lowercase(), kept.join("&"))
}

fn main() {
    let requests = [
        "https://Shop.example/shoes?size=42&color=red",
        "https://shop.example/shoes?color=red&size=42",
        "https://shop.example/shoes?color=red&size=42&utm_source=mail",
        "https://shop.example/shoes?color=red&size=42&fbclid=x81",
        "https://shop.example/shoes?color=red&size=43",
    ];
    let (mut plain, mut clean) = (HashSet::new(), HashSet::new());
    for url in requests {
        let a = if plain.insert(url) { "miss" } else { "hit " }; // insert says false if it was already there
        let b = if clean.insert(key(url)) { "miss" } else { "hit " };
        println!("whole address: {a}   clean key: {b}   {}", key(url));
    }
    println!("copies stored: {} against {}", plain.len(), clean.len());
}
