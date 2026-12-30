// 1.2 Networking that changes designs
// Program "dnscache" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 dnscache.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A resolver with a cache. Each lookup is (minute, name). The TTL says how long an answer may be kept.
use std::collections::HashMap;

fn main() {
    let ttl = 5; // minutes
    let lookups = [
        (0, "shop.example"),
        (1, "shop.example"),
        (3, "img.example"),
        (4, "shop.example"),
        (6, "shop.example"),
        (7, "img.example"),
        (12, "shop.example"),
    ];

    let mut cache = HashMap::new(); // name -> minute the cached answer expires
    let mut upstream = 0;
    for (minute, name) in lookups {
        match cache.get(name) {
            Some(&expires) if minute < expires => {
                println!("minute {minute:2} {name:13} from cache (expires at {expires})");
            }
            _ => {
                upstream += 1;
                cache.insert(name, minute + ttl);
                println!("minute {minute:2} {name:13} asked the authoritative server");
            }
        }
    }
    println!("{upstream} of {} lookups left the resolver", lookups.len());
}
