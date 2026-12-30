// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "totp" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add hmac sha1 in it.
// Save the file as src/main.rs and run it with cargo run.

// The six digits in an authenticator app: a shared secret, the clock and one HMAC (RFC 6238).
use hmac::{Hmac, KeyInit, Mac};
use sha1::Sha1;

const SECRET: &[u8] = b"12345678901234567890"; // the test secret of the RFC, never use it

fn code(step: u64, digits: usize) -> String {
    let mut mac = Hmac::<Sha1>::new_from_slice(SECRET).expect("a key of any length is fine");
    mac.update(&step.to_be_bytes());
    let h = mac.finalize().into_bytes();
    let start = (h[19] & 15) as usize; // the last half byte says where to look
    let number = u32::from_be_bytes([h[start], h[start + 1], h[start + 2], h[start + 3]]) & 0x7FFF_FFFF;
    format!("{:0digits$}", number % 10_u32.pow(digits as u32))
}

fn same(a: &str, b: &str) -> bool {
    a.len() == b.len() && a.bytes().zip(b.bytes()).fold(0, |different, (x, y)| different | (x ^ y)) == 0
}

#[derive(Default)]
struct Door {
    used: Option<u64>,
}

impl Door {
    fn check(&mut self, typed: &str, now: u64) -> bool {
        // now, or one step late
        for step in [now / 30, now / 30 - 1] {
            if self.used.is_none_or(|used| step > used) && same(typed, &code(step, 6)) {
                self.used = Some(step); // each code opens the door once
                return true;
            }
        }
        false
    }
}

fn main() {
    println!("test vector of the RFC at 59 s: {}", code(59 / 30, 8));
    let mut door = Door::default();
    let phone = code(1000 / 30, 6);
    println!("the app shows {phone} at second 1000");
    println!("typed at 1010: {}", door.check(&phone, 1010));
    println!("the same code again at 1012: {}", door.check(&phone, 1012));
    let late = code(1030 / 30, 6);
    println!("a code from 1030, typed at 1055: {}", door.check(&late, 1055));
    println!("a code from 1000, typed at 1100: {}", door.check(&phone, 1100));
}
