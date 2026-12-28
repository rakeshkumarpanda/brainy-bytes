//@note A u32 has exactly 32 bits, and wrapping_add says openly that what does not fit is dropped. In Python the & does this. A part is a slice, a view into the file, so cutting copies nothing.
//@varies The random bytes of Rust are others than those of Python, so the blocks by content are cut at other places. The blocks of equal size give the same numbers, and the conclusion is the same.
// Cut a file into blocks in two ways, put one byte in at the front, and see how much must be sent again.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use sha2::{Digest, Sha256};
use std::collections::HashSet;

type Gear = [u32; 256]; // one random number for each possible byte

fn fixed(data: &[u8]) -> Vec<&[u8]> {
    //@ The usual way: a cut after every 2,048 bytes.
    data.chunks(2048).collect()
}

fn by_content<'a>(data: &'a [u8], gear: &Gear) -> Vec<&'a [u8]> {
    let (low, high) = (512, 8192);
    let (mut parts, mut start, mut h) = (Vec::new(), 0, 0_u32);
    for (i, byte) in data.iter().enumerate() {
        //@ The sliding number. Old bytes are pushed out on the left, so only the last 32 count.
        h = (h << 1).wrapping_add(gear[usize::from(*byte)]); // only the last 32 bytes have a say
        let length = i + 1 - start;
        //@ Cut where the first eleven bits are zero, but not too early and not too late.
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
