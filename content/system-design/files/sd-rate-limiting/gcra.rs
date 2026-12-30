// 2.6 Rate limiting and load shedding
// Program "gcra" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 gcra.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// GCRA: the same decisions as a token bucket, with one number instead of two.
const STEP: i64 = 2000; // one request every 2,000 ms
const SIZE: i64 = 4; // and up to 4 at once

struct Bucket {
    tokens: i64, // counted in ms, so that nothing is rounded
    last: i64,
}

impl Bucket {
    fn allow(&mut self, now: i64) -> bool {
        self.tokens = (SIZE * STEP).min(self.tokens + now - self.last);
        self.last = now;
        let ok = self.tokens >= STEP;
        if ok {
            self.tokens -= STEP;
        }
        ok
    }
}

struct Gcra {
    due: i64, // when the next request would come at an even pace
}

impl Gcra {
    fn allow(&mut self, now: i64) -> bool {
        let start = self.due.max(now);
        let ok = start - now <= (SIZE - 1) * STEP; // how far ahead of the pace may somebody be
        if ok {
            self.due = start + STEP;
        }
        ok
    }
}

struct Random(u64);

impl Random {
    fn below(&mut self, limit: u64) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        (z ^ (z >> 31)) % limit
    }
}

fn main() {
    let mut random = Random(7);
    let mut bucket = Bucket { tokens: SIZE * STEP, last: 0 };
    let mut gcra = Gcra { due: 0 };
    let (mut now, mut yes, mut same) = (0, 0, 0);
    for _ in 0..100 {
        now += random.below(2600) as i64;
        let (a, b) = (bucket.allow(now), gcra.allow(now));
        yes += i32::from(a);
        same += i32::from(a == b);
    }
    println!("allowed {yes} of 100, equal decisions: {same}");
}
