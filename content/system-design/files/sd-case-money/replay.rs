// 8.7 Design payments, a wallet and a stock exchange
// Program "replay" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add hex serde_json sha2 and cargo add serde --features derive in it.
// Save the file as src/main.rs and run it with cargo run.

// The same orders in the same sequence give the same exchange. In another sequence they give another one.
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;

#[derive(Serialize, Deserialize)]
struct State {
    money: BTreeMap<String, i64>,
    stock: i64,
}

const EMPTY: &str = r#"{"money": {}, "stock": 10}"#;

fn engine(log: &[(&str, i64)], start: &str) -> serde_json::Result<String> {
    let mut state: State = serde_json::from_str(start)?; // begin empty, or from a saved snapshot
    // one after the other: no clock, no dice, no threads
    for &(who, shares) in log {
        let n = shares.min(state.stock);
        state.stock -= n;
        *state.money.entry(who.into()).or_default() -= n * 100;
    }
    Ok(serde_json::to_string(&state)?.replace(':', ": ").replace(',', ", "))
}

fn mark(state: &str) -> String {
    hex::encode(&Sha256::digest(state)[..4])
}

fn main() -> serde_json::Result<()> {
    let log = [("Asha", 6), ("Bela", 6), ("Chen", 2)]; // the sequencer has given them the numbers 1, 2 and 3
    let (first, second) = (engine(&log, EMPTY)?, engine(&log, EMPTY)?);
    println!("first copy  {} {first}", mark(&first));
    println!("second copy {} {second}", mark(&second));
    let other = engine(&[log[1], log[0], log[2]], EMPTY)?;
    println!("other order {} {other}", mark(&other));

    let snapshot = engine(&log[..2], EMPTY)?; // saved after order 2, then the machine died
    let again = engine(&log[2..], &snapshot)?; // a new machine loads it and replays the rest
    println!("after the crash {} the same as before: {}", mark(&again), again == first);
    Ok(())
}
