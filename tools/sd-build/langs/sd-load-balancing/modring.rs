//@note The hash comes from the crate sha2. The ring is a sorted Vec, and partition_point does a binary search in it, which is the work of bisect in the Python version.
// 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
use sha2::{Digest, Sha256};

//@ A hash: the same text always gives the same number, and it looks random. The first 4 bytes are enough.
fn h(text: &str) -> u32 {
    let digest = Sha256::digest(text);
    u32::from_be_bytes([digest[0], digest[1], digest[2], digest[3]])
}

fn by_modulo(users: &[u32], n: u32) -> Vec<usize> {
    //@ The simple rule: the remainder after dividing by the number of servers.
    users.iter().map(|u| (u % n) as usize).collect()
}

fn by_ring(users: &[u32], n: usize, points: usize) -> Vec<usize> {
    //@ Each server gets several points on the ring under different names.
    let name = |s: usize, p: usize| format!("server-{s}-{p}");
    let mut ring: Vec<(u32, usize)> = (0..n).flat_map(|s| (0..points).map(move |p| (h(&name(s, p)), s))).collect();
    ring.sort();
    let owner = |&u: &u32| {
        //@ The next point clockwise comes after all points up to u. The remainder jumps over the top of the ring.
        let next = ring.partition_point(|&(at, _)| at <= u);
        ring[next % ring.len()].1
    };
    users.iter().map(owner).collect()
}

fn report(name: &str, before: &[usize], after: &[usize]) {
    //@ Compare the server of each user before and after the change.
    let moved = before.iter().zip(after).filter(|(a, b)| a != b).count();
    let sizes: Vec<usize> = (0..5).map(|s| after.iter().filter(|&&server| server == s).count()).collect();
    println!("{name:22} moved {:3.0}%   users per server {sizes:?}", 100.0 * moved as f64 / after.len() as f64);
}

fn main() {
    let users: Vec<u32> = (0..1000).map(|i| h(&format!("user-{i}"))).collect();
    report("hash modulo N", &by_modulo(&users, 4), &by_modulo(&users, 5));
    report("ring, 1 point each", &by_ring(&users, 4, 1), &by_ring(&users, 5, 1));
    report("ring, 100 points each", &by_ring(&users, 4, 100), &by_ring(&users, 5, 100));
}
