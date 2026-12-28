//== starter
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
    // your code here
    String::new()
}
//== solution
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
//== tests
decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)
decide(Token { alg: Some("none"), seal_ok: false, iss: Some("L"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)
decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["photos", "mail"])), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)
decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(One("my-orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)
decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["orders"])), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 129)
decide(Token { alg: Some("RS256"), seal_ok: true, iss: Some("L"), aud: Some(Many(&["orders"])), exp: None, sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 5)
decide(Token { alg: Some("orders"), seal_ok: true, iss: Some("me"), aud: Some(One("orders")), exp: Some(100), sub: "asha" }, &[("L", "RS256"), ("me", "orders")], 50)
