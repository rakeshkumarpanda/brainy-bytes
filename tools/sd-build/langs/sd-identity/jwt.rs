//@note The function check returns a Result: Ok is a welcome, and Err carries the reason of the refusal, so the question mark ends the check at the first problem. verify_slice of the crate hmac does the work of compare_digest. In a project take the crate jsonwebtoken.
//@varies serde_json writes no spaces, so the second part of the token is a little shorter.
// A signed token by hand. Anybody can read it, but nobody without the key can change it.
use base64::{Engine, prelude::BASE64_URL_SAFE_NO_PAD};
use hmac::{Hmac, KeyInit, Mac};
use serde::{Deserialize, Serialize};
use sha2::Sha256;

const KEY: &[u8] = b"a long random secret that only the server knows";

#[derive(Serialize, Deserialize)]
struct Claims {
    iss: String,
    aud: String,
    sub: String,
    exp: u64,
}

#[derive(Deserialize)]
struct Head {
    alg: String,
}

fn b64(data: impl AsRef<[u8]>) -> String {
    BASE64_URL_SAFE_NO_PAD.encode(data)
}

fn unb64(text: &str) -> Vec<u8> {
    BASE64_URL_SAFE_NO_PAD.decode(text).unwrap_or_default() // no JSON and no seal fits an empty text
}

fn seal(text: &str) -> Hmac<Sha256> {
    Hmac::<Sha256>::new_from_slice(KEY).expect("a key of any length is fine").chain_update(text)
}

fn sign(claims: &Claims) -> serde_json::Result<String> {
    let body = b64(r#"{"alg":"HS256","typ":"JWT"}"#) + "." + &b64(serde_json::to_string(claims)?);
    let sig = b64(seal(&body).finalize().into_bytes());
    Ok(format!("{body}.{sig}"))
}

fn check(token: &str, now: u64, issuer: &str, audience: &str) -> Result<String, &'static str> {
    let (body, sig) = token.rsplit_once('.').ok_or("not a token")?;
    let (head, payload) = body.split_once('.').ok_or("not a token")?;
    let head: Head = serde_json::from_slice(&unb64(head)).map_err(|_| "method")?;
    // we decide the method, not the token
    if head.alg != "HS256" {
        return Err("method");
    }
    seal(body).verify_slice(&unb64(sig)).map_err(|_| "seal")?;
    let c: Claims = serde_json::from_slice(&unb64(payload)).map_err(|_| "content")?; // only now do we believe the content
    if c.iss != issuer || c.aud != audience {
        return Err("not from there or not for us");
    }
    if now >= c.exp {
        return Err("too old");
    }
    Ok(format!("welcome {}", c.sub))
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let claims = Claims { iss: "login.shop".into(), aud: "orders".into(), sub: "asha".into(), exp: 1600 };
    let token = sign(&claims)?;
    let parts: Vec<&str> = token.split('.').collect();
    println!("three parts of {} {} {} characters", parts[0].len(), parts[1].len(), parts[2].len());
    let content = String::from_utf8(unb64(parts[1]))?;
    println!("anybody can read: {content}");

    let changed = b64(content.replace("asha", "root"));
    let with_new_name = format!("{}.{changed}.{}", parts[0], parts[2]);
    let unsigned = format!("{}.{changed}.", b64(r#"{"alg":"none"}"#));
    for (what, token, now, audience) in [
        ("as it is", &token, 1000, "orders"),
        ("changed name", &with_new_name, 1000, "orders"),
        ("without a seal", &unsigned, 1000, "orders"),
        ("at another service", &token, 1000, "payments"),
        ("later", &token, 1700, "orders"),
    ] {
        let answer = check(token, now, "login.shop", audience).unwrap_or_else(|reason| format!("refused: {reason}"));
        println!("{what:18} {answer}");
    }
    Ok(())
}
