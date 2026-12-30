// 2.4 Object and blob storage
// Program "presign" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add hex hmac sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// A signed address: the app writes a permission into the URL, and the store checks it without asking the app.
use hmac::{Hmac, KeyInit, Mac};
use sha2::Sha256;

const SECRET: &[u8] = b"known to the app and the store only";

#[derive(Clone, Copy)]
struct SignedUrl<'a> {
    method: &'a str,
    key: &'a str,
    max: u32,
    expires: u32,
    sig: [u8; 8],
}

fn sign(method: &str, key: &str, max_bytes: u32, expires: u32) -> Hmac<Sha256> {
    let text = format!("{method} {key} {max_bytes} {expires}");
    Hmac::new_from_slice(SECRET).expect("a key of any length is fine").chain_update(text)
}

fn make_url<'a>(method: &'a str, key: &'a str, max_bytes: u32, now: u32, seconds: u32) -> SignedUrl<'a> {
    let expires = now + seconds;
    let whole = sign(method, key, max_bytes, expires).finalize().into_bytes();
    let mut sig = [0; 8];
    sig.copy_from_slice(&whole[..8]);
    SignedUrl { method, key, max: max_bytes, expires, sig }
}

fn store_check(url: &SignedUrl, method: &str, size: u32, now: u32) -> &'static str {
    let good = sign(method, url.key, url.max, url.expires);
    if good.verify_truncated_left(&url.sig).is_err() {
        "403 wrong signature"
    } else if now > url.expires {
        "403 too late"
    } else if size > url.max {
        "413 too large"
    } else {
        "200 stored"
    }
}

fn main() {
    let url = make_url("PUT", "users/17/cat.jpg", 5_000_000, 1000, 300);
    println!("signature {}", hex::encode(url.sig));
    println!("as agreed         {}", store_check(&url, url.method, 2_000_000, 1100));
    println!("ten minutes later {}", store_check(&url, "PUT", 2_000_000, 1600));
    println!("a huge file       {}", store_check(&url, "PUT", 9_000_000, 1100));
    println!("DELETE instead    {}", store_check(&url, "DELETE", 0, 1100));
    println!("other user's file {}", store_check(&SignedUrl { key: "users/18/cat.jpg", ..url }, "PUT", 2_000_000, 1100));
    println!("longer time       {}", store_check(&SignedUrl { expires: 9999, ..url }, "PUT", 2_000_000, 1600));
}
