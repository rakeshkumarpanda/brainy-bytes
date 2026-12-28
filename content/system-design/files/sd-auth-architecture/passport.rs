// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "passport" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add hmac serde_json sha2 and cargo add serde --features derive in it.
// Save the file as src/main.rs and run it with cargo run.

// Who is asking, on whose behalf, and for which service? A small letter that is rewritten at each step.
use hmac::{Hmac, KeyInit, Mac};
use serde::{Deserialize, Serialize};
use sha2::Sha256;

#[derive(Serialize, Deserialize)]
struct Letter {
    from: String,
    to: String,
    user: String,
    scope: Vec<String>,
    exp: u32,
}

struct Message {
    body: String,
    seal: Vec<u8>,
}

// one key for each sender, toys here
fn key(sender: &str) -> &'static [u8] {
    match sender {
        "gateway" => b"g",
        "orders" => b"o",
        "prices" => b"p",
        _ => b"",
    }
}

fn callers(service: &str) -> &'static [&'static str] {
    match service {
        "orders" => &["gateway"],
        "prices" | "payments" => &["orders"],
        _ => &[],
    }
}

fn seal(sender: &str, body: &str) -> Hmac<Sha256> {
    Hmac::<Sha256>::new_from_slice(key(sender)).expect("a key of any length is fine").chain_update(body)
}

fn letter(sender: &str, to: &str, user: &str, scope: &[&str], now: u32) -> serde_json::Result<Message> {
    let scope = scope.iter().map(|right| right.to_string()).collect();
    let body = serde_json::to_string(&Letter { from: sender.into(), to: to.into(), user: user.into(), scope, exp: now + 60 })?;
    let seal = seal(sender, &body).finalize().into_bytes().to_vec();
    Ok(Message { body, seal })
}

fn accept(me: &str, needs: &str, message: &Message, now: u32) -> Result<String, String> {
    let c: Letter = serde_json::from_str(&message.body).map_err(|_| "not a letter")?;
    seal(&c.from, &message.body).verify_slice(&message.seal).map_err(|_| "seal")?;
    if c.to != me {
        return Err(format!("written to {}", c.to));
    }
    if !callers(me).contains(&c.from.as_str()) {
        return Err(format!("{} may not call {me}", c.from));
    }
    if now >= c.exp {
        return Err("too old".into());
    }
    if !c.scope.iter().any(|right| right == needs) {
        return Err(format!("no right for {needs}"));
    }
    Ok(format!("ok, {} asks for {}", c.from, c.user))
}

fn main() -> serde_json::Result<()> {
    let show = |what: &str, answer: Result<String, String>| {
        println!("{what:21} {}", answer.unwrap_or_else(|reason| format!("refused: {reason}")));
    };
    let first = letter("gateway", "orders", "asha", &["orders.read", "pay"], 0)?;
    show("orders:", accept("orders", "orders.read", &first, 1));
    let second = letter("orders", "payments", "asha", &["pay"], 1)?; // a new letter with fewer rights
    show("payments:", accept("payments", "pay", &second, 2));
    show("the first one reused:", accept("payments", "pay", &first, 2));
    show("prices tries to pay:", accept("payments", "pay", &letter("prices", "payments", "asha", &["pay"], 2)?, 3));
    let changed = Message { body: second.body.replace("asha", "ben"), seal: second.seal.clone() };
    show("a changed name:", accept("payments", "pay", &changed, 3));
    show("two minutes later:", accept("payments", "pay", &second, 121));
    Ok(())
}
