// 8.15 Staff level design
// Program "ratchet" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 ratchet.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A ratchet turns in one direction only. The number of old calls may fall and may never rise again.
use std::collections::HashMap;

fn check(allowed: &mut HashMap<&str, u32>, counted: &[(&'static str, u32)]) -> bool {
    let mut ok = true;
    for &(team, now) in counted {
        let limit = allowed.get(team).copied().unwrap_or(0);
        if now > limit {
            ok = false;
            println!("  {team}: {now} old calls, allowed are {limit}. Use the new login instead.");
        } else if now < limit {
            allowed.insert(team, now);
            println!("  {team}: {limit} down to {now}, and that is the new limit");
        }
    }
    ok
}

fn main() {
    let mut allowed = HashMap::from([("shop", 14), ("search", 6), ("billing", 9)]);
    let changes = [
        ("shop moves five pages", vec![("shop", 9), ("search", 6), ("billing", 9)]),
        ("search copies an old example", vec![("shop", 9), ("search", 7), ("billing", 9)]),
        ("a new team starts with the old way", vec![("shop", 9), ("search", 6), ("billing", 9), ("coupons", 1)]),
        ("billing is finished", vec![("shop", 9), ("search", 6), ("billing", 0)]),
        ("shop goes back a little", vec![("shop", 11), ("search", 6), ("billing", 0)]),
    ];
    for (what, counted) in changes {
        println!("{what}");
        println!("{}", if check(&mut allowed, &counted) { "  merged" } else { "  stopped" });
    }
    println!("left: {} of 29", allowed.values().sum::<u32>());
}
