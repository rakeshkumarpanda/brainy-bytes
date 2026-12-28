// 8.1 URL shortener and pastebin
// Program "names" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// From a counter to codes that show no order: write the number in base 62, after shuffling it with a secret.
use sha2::{Digest, Sha256};

const LETTERS: &[u8; 62] = b"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
const SPACE: u64 = 62u64.pow(7); // all codes with seven characters
const HALF: u64 = 1 << 21;
const SECRET: &str = "keep me in the vault";
const FORWARD: [u32; 4] = [0, 1, 2, 3];
const BACKWARD: [u32; 4] = [3, 2, 1, 0];

fn base62(mut number: u64, length: usize) -> String {
    let mut signs = Vec::new();
    for _ in 0..length {
        signs.push(char::from(LETTERS[(number % 62) as usize]));
        number /= 62;
    }
    signs.iter().rev().collect()
}

fn mix(step: u32, half: u64, secret: &str) -> u64 {
    let hash = Sha256::digest(format!("{secret}/{step}/{half}"));
    u64::from(u32::from_be_bytes([hash[0], hash[1], hash[2], hash[3]])) % HALF
}

/// A Feistel network: every number below 2**42 gets a different number below 2**42.
fn shuffle(number: u64, secret: &str, rounds: [u32; 4]) -> u64 {
    let (mut left, mut right) = (number / HALF, number % HALF);
    for step in rounds {
        (left, right) = (right, left ^ mix(step, right, secret));
    }
    right * HALF + left // the halves change places once more
}

fn code(number: u64, secret: &str) -> u64 {
    let mut number = shuffle(number, secret, FORWARD);
    // 2**42 is a little larger than 62**7
    while number >= SPACE {
        number = shuffle(number, secret, FORWARD);
    }
    number
}

fn main() {
    println!("125 in base 62: {} because 125 = 2 x 62 + 1", base62(125, 2));
    println!("number        plain     shuffled");
    for n in [1_000_001, 1_000_002, 1_000_003] {
        println!("{n:9}   {}      {}", base62(n, 7), base62(code(n, SECRET), 7));
    }
    let mut back = shuffle(code(1_000_003, SECRET), SECRET, BACKWARD); // the rounds in the other order
    while back >= SPACE {
        back = shuffle(back, SECRET, BACKWARD);
    }
    println!("with the secret we get back: {back}");
}
