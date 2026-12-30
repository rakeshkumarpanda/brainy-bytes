// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "signature" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add hex hmac sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// How a receiver checks that a webhook is real, whole and fresh. The sender and the receiver share a secret.
use hmac::{Hmac, KeyInit, Mac};
use sha2::Sha256;
use std::collections::HashSet;

const SECRET: &[u8] = b"whsec_demo_only";

fn seal(time: u64, body: &str) -> Hmac<Sha256> {
    let mac = Hmac::<Sha256>::new_from_slice(SECRET).expect("a key of any length is fine");
    mac.chain_update(format!("{time}.{body}")) // the time is a part of what is signed
}

fn sign(body: &str, now: u64) -> String {
    format!("t={now},v1={}", hex::encode(seal(now, body).finalize().into_bytes()))
}

/// The time and the seal from a header such as t=1000,v1=5b9d...
fn parts(header: &str) -> Option<(u64, Vec<u8>)> {
    let (time, seal) = header.split_once(',')?;
    Some((time.strip_prefix("t=")?.parse().ok()?, hex::decode(seal.strip_prefix("v1=")?).ok()?))
}

fn receive(handled: &mut HashSet<String>, header: &str, body: &str, event_id: &str, now: u64) -> &'static str {
    let Some((time, given)) = parts(header) else {
        return "400 unreadable header";
    };
    // takes equally long wherever the first difference is
    if seal(time, body).verify_slice(&given).is_err() {
        return "400 wrong signature";
    }
    if now.abs_diff(time) > 300 {
        return "400 too old";
    }
    if !handled.insert(event_id.to_string()) {
        return "200 already handled";
    }
    "200 put into the queue"
}

fn main() {
    let body = r#"{"id":"evt_1","type":"order.paid","amount":500}"#;
    let header = sign(body, 1000);
    let mut handled = HashSet::new();
    let mut receive = |header: &str, body: &str, now| receive(&mut handled, header, body, "evt_1", now);
    println!("{}...", &header[..30]);
    println!("the real one        : {}", receive(&header, body, 1002));
    println!("sent again          : {}", receive(&sign(body, 1060), body, 1061));
    println!("amount changed      : {}", receive(&header, &body.replace("500", "900"), 1002));
    println!("one space added     : {}", receive(&header, &body.replace(':', ": "), 1002));
    println!("replayed an hour on : {}", receive(&header, body, 4600));
    println!("new time, old seal  : {}", receive(&header.replace("t=1000", "t=4600"), body, 4600));
}
