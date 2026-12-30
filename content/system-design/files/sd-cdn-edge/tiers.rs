// 2.3 CDNs and the edge
// Program "tiers" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 tiers.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// 100 edge cities, one origin. A page lives 60 seconds at the edge. How often is the origin asked?
const CITIES: usize = 100;
const LIFE: i32 = 60;
const HOUR: i32 = 3600;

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

fn one_hour(readers_per_second: u32, shield: bool, random: &mut Random) -> (f64, u32) {
    let mut edge = [-LIFE; CITIES];
    let mut middle = -LIFE; // when the shield got its copy
    let (mut origin, mut edge_hits, mut reads) = (0, 0, 0);
    for second in 0..HOUR {
        for _ in 0..readers_per_second {
            reads += 1;
            let copy = &mut edge[random.below(CITIES)];
            if second - *copy < LIFE {
                edge_hits += 1;
                continue;
            }
            *copy = second;
            if shield && second - middle < LIFE {
                continue;
            }
            origin += 1;
            middle = second;
        }
    }
    (edge_hits as f64 / reads as f64, origin)
}

/// Writes 6000 as 6,000.
fn thousands(n: u32) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() {
    let mut random = Random(14);
    println!("readers/s   edge hit rate   origin without shield   origin with shield");
    for rate in [1, 10, 100] {
        let (hit, alone) = one_hour(rate, false, &mut random);
        let (_, behind) = one_hour(rate, true, &mut random);
        println!("{rate:9}   {:11.0}%   {:>21}   {behind:18}", hit * 100.0, thousands(alone));
    }
}
