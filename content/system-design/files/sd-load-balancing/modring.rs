// 2.1 Load balancers, proxies and gateways
// Program "modring" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
use sha2::{Digest, Sha256};

fn h(text: &str) -> u32 {
    let digest = Sha256::digest(text);
    u32::from_be_bytes([digest[0], digest[1], digest[2], digest[3]])
}

fn by_modulo(users: &[u32], n: u32) -> Vec<usize> {
    users.iter().map(|u| (u % n) as usize).collect()
}

fn by_ring(users: &[u32], n: usize, points: usize) -> Vec<usize> {
    let name = |s: usize, p: usize| format!("server-{s}-{p}");
    let mut ring: Vec<(u32, usize)> = (0..n).flat_map(|s| (0..points).map(move |p| (h(&name(s, p)), s))).collect();
    ring.sort();
    let owner = |&u: &u32| {
        let next = ring.partition_point(|&(at, _)| at <= u);
        ring[next % ring.len()].1
    };
    users.iter().map(owner).collect()
}

fn report(name: &str, before: &[usize], after: &[usize]) {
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
