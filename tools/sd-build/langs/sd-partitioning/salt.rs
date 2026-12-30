//@note The machines are numbered from 0 to 7, so a plain list of eight numbers does the work of the Counter. The last four bytes of the md5 are enough for the remainder of a division by 8. The crate md-5 calculates the hash.
use md5::{Digest, Md5};
use std::collections::HashSet;

const MACHINES: usize = 8;
//@ An assumed limit of one machine for this example.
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
            //@ The salt. Piece number n modulo pieces.
            load[machine(&format!("final#{}", n % pieces))] += 1;
        }
        //@ On how many machines the pieces have landed.
        let touched: HashSet<usize> = (0..pieces).map(|p| machine(&format!("final#{p}"))).collect();
        let top = load.into_iter().max().unwrap_or(0);
        println!(
            "{pieces:3} pieces: fullest machine {top:5} writes {} reading the channel asks {pieces} keys on {} machines",
            if top > LIMIT { "too much" } else { "fine    " },
            touched.len()
        );
    }
}
