//@note The standard library of Rust has no random numbers. Most programs take the crate rand. Here a small generator called SplitMix64 stands in the program, so that it runs without any crate.
//@varies The random numbers are others than those of Python, so the pauses in the last column are not the ones that the text names. The doubled wait is the same, and here too the three pauses before the fifth try lie between 15 and 27 seconds.
// How long to wait before the next try: fixed, doubled, and doubled with full jitter.
const BASE: u32 = 2; // seconds
const CAP: u32 = 60;

struct Random(u64);

impl Random {
    /// SplitMix64: a random number from 0 up to 1.
    fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        (z ^ (z >> 31)) as f64 / u64::MAX as f64
    }
}

fn doubled(attempt: u32) -> u32 {
    CAP.min(BASE * 2_u32.pow(attempt))
}

fn main() {
    let mut random = Random(35);
    println!("try   doubled wait   three messages with full jitter");
    for attempt in 0..7 {
        let longest = doubled(attempt);
        let waits: Vec<String> = (0..3).map(|_| format!("{:.1}", random.next() * longest as f64)).collect();
        println!("{:3}   {longest:6} s        [{}]", attempt + 1, waits.join(", "));
    }
}
