// 2.1 Load balancers, proxies and gateways
// Program "choices" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 choices.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// 1,000 requests are placed on 1,000 servers. How full is the fullest server?
const N: usize = 1000;

struct Random(u64);

impl Random {
    /// SplitMix64: a random number from 0 up to n - 1.
    fn below(&mut self, n: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) % n as u64) as usize
    }
}

fn fullest(choices: usize, random: &mut Random) -> (u32, usize) {
    let mut load = [0; N];
    for _ in 0..N {
        let mut best = random.below(N);
        for _ in 1..choices {
            let other = random.below(N);
            if load[other] < load[best] {
                best = other;
            }
        }
        load[best] += 1;
    }
    let most = load.iter().copied().max().unwrap_or(0);
    (most, load.iter().filter(|&&n| n == 0).count())
}

// Now the balancer sees only an old picture of the load. It is renewed after every 100 requests.
fn biggest_burst(rule: &str, random: &mut Random) -> u32 {
    let mut open_now = [0; 20];
    let mut burst = 0;
    for _ in 0..50 {
        let seen = open_now; // the picture for the next 100 requests, a copy
        let mut got = [0; 20];
        for _ in 0..100 {
            let s = if rule == "least busy" {
                (0..20).min_by_key(|&k| seen[k]).unwrap_or(0)
            } else {
                let a = random.below(20);
                let b = (a + 1 + random.below(19)) % 20; // another server than a
                if seen[a] <= seen[b] { a } else { b }
            };
            got[s] += 1;
        }
        for (open, new) in open_now.iter_mut().zip(got) {
            burst = burst.max(new);
            *open += new;
        }
    }
    burst
}

fn main() {
    let mut random = Random(1);
    println!("look at   fullest server (20 runs)   idle servers");
    for choices in 1..=3 {
        let runs: Vec<_> = (0..20).map(|_| fullest(choices, &mut random)).collect();
        let least = runs.iter().map(|r| r.0).min().unwrap_or(0);
        let most = runs.iter().map(|r| r.0).max().unwrap_or(0);
        let idle = runs.iter().map(|r| r.1).sum::<usize>() as f64 / runs.len() as f64;
        println!("{choices}         {least} to {most}                     {:.0}%", idle / N as f64 * 100.0);
    }
    println!("20 servers, a fair burst would be 5 requests per server");
    for rule in ["least busy", "two choices"] {
        println!("  {rule:12} biggest burst on one server: {}", biggest_burst(rule, &mut random));
    }
}
