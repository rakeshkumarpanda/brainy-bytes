// 8.8 Design video streaming and file sync
// Program "cdc" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add rand sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// Cut a file into blocks in two ways, put one byte in at the front, and see how much must be sent again.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use sha2::{Digest, Sha256};
use std::collections::HashSet;

type Gear = [u32; 256]; // one random number for each possible byte

fn fixed(data: &[u8]) -> Vec<&[u8]> {
    data.chunks(2048).collect()
}

fn by_content<'a>(data: &'a [u8], gear: &Gear) -> Vec<&'a [u8]> {
    let (low, high) = (512, 8192);
    let (mut parts, mut start, mut h) = (Vec::new(), 0, 0_u32);
    for (i, byte) in data.iter().enumerate() {
        h = (h << 1).wrapping_add(gear[usize::from(*byte)]); // only the last 32 bytes have a say
        let length = i + 1 - start;
        if length >= low && h >> 21 == 0 || length == high {
            // true for about 1 of 2,048 places
            parts.push(&data[start..=i]);
            start = i + 1;
        }
    }
    if start < data.len() {
        parts.push(&data[start..]);
    }
    parts
}

fn again(old: &[&[u8]], new: &[&[u8]]) -> String {
    let known: HashSet<_> = old.iter().map(Sha256::digest).collect();
    let fresh: Vec<_> = new.iter().filter(|part| !known.contains(&Sha256::digest(part))).collect();
    let bytes: usize = fresh.iter().map(|part| part.len()).sum();
    format!("{} blocks, {} to send, {bytes} bytes", new.len(), fresh.len())
}

fn main() {
    let mut dice = StdRng::seed_from_u64(1);
    let mut file = vec![0_u8; 60_000];
    dice.fill(&mut file[..]);
    let gear: Gear = dice.random();

    let changes = [
        ("one byte at the front", [b"X", &file[..]].concat()),
        ("ten bytes in the middle", [&file[..30_000], b"0123456789", &file[30_000..]].concat()),
        ("one byte replaced", [&file[..30_000], b"X", &file[30_001..]].concat()),
    ];
    for (name, new) in &changes {
        println!("{name}");
        println!("   equal size: {}", again(&fixed(&file), &fixed(new)));
        println!("   by content: {}", again(&by_content(&file, &gear), &by_content(new, &gear)));
    }
}
