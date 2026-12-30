// 3.6 Partitioning and sharding
// Program "salt" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add md-5 in it.
// Save the file as src/main.rs and run it with cargo run.

use md5::{Digest, Md5};
use std::collections::HashSet;

const MACHINES: usize = 8;
const LIMIT: u32 = 2000; // what one machine can take in a second

fn machine(key: &str) -> usize {
    let sum = Md5::digest(key);
    u32::from_be_bytes([sum[12], sum[13], sum[14], sum[15]]) as usize % MACHINES
}

fn main() {
    // writes in one second: 7,000 for ordinary channels, one each, and 3,000 for one channel with a famous match
    for pieces in [1, 4, 16, 64] {
        let mut load = [0; MACHINES];
        for i in 0..7000 {
            load[machine(&format!("channel-{i}"))] += 1;
        }
        for n in 0..3000 {
            load[machine(&format!("final#{}", n % pieces))] += 1;
        }
        let touched: HashSet<usize> = (0..pieces).map(|p| machine(&format!("final#{p}"))).collect();
        let top = load.into_iter().max().unwrap_or(0);
        println!(
            "{pieces:3} pieces: fullest machine {top:5} writes {} reading the channel asks {pieces} keys on {} machines",
            if top > LIMIT { "too much" } else { "fine    " },
            touched.len()
        );
    }
}
