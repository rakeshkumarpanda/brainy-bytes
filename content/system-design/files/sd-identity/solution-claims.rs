// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Assignment: Ask the questions in the right order. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-claims.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::HashMap;

enum Audience {
    One(&'static str),
    Many(&'static [&'static str]),
}
use Audience::{Many, One};

struct Token {
    alg: Option<&'static str>,
    seal_ok: bool,
    iss: Option<&'static str>,
    aud: Option<Audience>,
    exp: Option<i32>,
    sub: &'static str,
}

/// The rules are pairs: an issuer and its method, or "me" and your own name.
fn decide(token: Token, rules: &[(&str, &str)], now: i32) -> String {
    let rules: HashMap<_, _> = rules.iter().copied().collect();
    let Some(method) = token.iss.filter(|issuer| *issuer != "me").and_then(|issuer| rules.get(issuer)) else {
        return "issuer".into();
    };
    if token.alg != Some(*method) {
        return "method".into();
    }
    if !token.seal_ok {
        return "seal".into();
    }
    let for_us = match token.aud {
        Some(One(name)) => name == rules["me"],
        Some(Many(names)) => names.contains(&rules["me"]),
        None => false,
    };
    if !for_us {
        return "audience".into();
    }
    if token.exp.is_none_or(|exp| now >= exp + 30) {
        return "expired".into();
    }
    format!("ok {}", token.sub)
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50))) {
        Ok(text) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, &text, r#""ok asha""#),
        Err(_) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, "a panic", r#""ok asha""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Token { alg: Some("none"), seal_ok: false, iss: Some("L"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50))) {
        Ok(text) => report(r#"decide(Token { alg: Some("none"), seal_ok: false, iss: Some("L"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, &text, r#""method""#),
        Err(_) => report(r#"decide(Token { alg: Some("none"), seal_ok: false, iss: Some("L"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, "a panic", r#""method""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["photos", "mail"])), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50))) {
        Ok(text) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["photos", "mail"])), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, &text, r#""audience""#),
        Err(_) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["photos", "mail"])), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, "a panic", r#""audience""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(One("my-orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50))) {
        Ok(text) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(One("my-orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, &text, r#""audience""#),
        Err(_) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(One("my-orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, "a panic", r#""audience""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["orders"])), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 129))) {
        Ok(text) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["orders"])), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 129)"#, &text, r#""ok asha""#),
        Err(_) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["orders"])), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 129)"#, "a panic", r#""ok asha""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["orders"])), exp: None, sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 5))) {
        Ok(text) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["orders"])), exp: None, sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 5)"#, &text, r#""expired""#),
        Err(_) => report(r#"decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["orders"])), exp: None, sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 5)"#, "a panic", r#""expired""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", decide(Token { alg: Some("orders"), seal_ok: true, iss: Some("me"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50))) {
        Ok(text) => report(r#"decide(Token { alg: Some("orders"), seal_ok: true, iss: Some("me"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, &text, r#""issuer""#),
        Err(_) => report(r#"decide(Token { alg: Some("orders"), seal_ok: true, iss: Some("me"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)"#, "a panic", r#""issuer""#),
    }
}
