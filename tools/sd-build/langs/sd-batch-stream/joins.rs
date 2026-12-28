//@note The Rust standard library has neither a checksum nor random numbers. Real programs take the crates crc32fast and rand. Here both are written out in a few lines, so that the program needs nothing else.
//@varies The random numbers are others than those of Python, so the loads differ a little and the conclusion is the same.
use std::collections::HashMap;

const MACHINES: usize = 4;

struct Random(u64);

impl Random {
    /// A number from 0 up to end, without end. The generator is called SplitMix64.
    fn below(&mut self, end: u64) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        (z ^ (z >> 31)) % end
    }
}

fn crc32(text: &str) -> u32 {
    let mut sum = u32::MAX;
    for byte in text.bytes() {
        sum ^= u32::from(byte);
        for _ in 0..8 {
            sum = (sum >> 1) ^ (if sum & 1 == 1 { 0xedb8_8320 } else { 0 });
        }
    }
    !sum
}

fn home_of(key: &str) -> usize {
    crc32(key) as usize % MACHINES
}

type Row = (String, u32);

/// Send both tables over the network, so that equal keys meet on one machine.
fn shuffle_join(rows: &[Row]) -> (usize, [usize; MACHINES]) {
    let (mut moved, mut load) = (0, [0; MACHINES]);
    for (i, (shop, _)) in rows.iter().enumerate() {
        let target = home_of(shop);
        if target != i % MACHINES {
            moved += 1; // row i lies on machine i % 4 at the start
        }
        load[target] += 1;
    }
    (moved, load)
}

/// Leave the large table where it is and copy the small one to every machine.
fn broadcast_join(rows: &[Row], shops: &HashMap<String, String>) -> (usize, [usize; MACHINES]) {
    (shops.len() * MACHINES, [rows.len() / MACHINES; MACHINES])
}

/// Cut the hot key into pieces: s7#0, s7#1 and so on. The other table is copied for each piece.
fn salted_join(rows: &[Row], hot: &str, pieces: usize) -> [usize; MACHINES] {
    let mut load = [0; MACHINES];
    for (i, (shop, _)) in rows.iter().enumerate() {
        let home = if shop == hot { home_of(&format!("{shop}#{}", i % pieces)) } else { home_of(shop) };
        load[home] += 1;
    }
    load
}

fn show(load: [usize; MACHINES]) -> String {
    format!("load {load:?}, slowest {}", load.iter().max().unwrap_or(&0))
}

fn main() {
    let mut random = Random(3);
    let shops: HashMap<_, _> = (0..100).map(|n| (format!("s{n}"), format!("city {}", n % 5))).collect(); // a small table, 100 rows
    let sales: Vec<Row> = (0..20_000).map(|_| (format!("s{}", random.below(100)), 10)).collect(); // a large one
    // half of all sales in one shop
    let skewed: Vec<Row> =
        sales.iter().map(|row| if random.below(2) == 0 { ("s7".to_string(), 10) } else { row.clone() }).collect();

    for (name, rows) in [("even", &sales), ("skewed", &skewed)] {
        let (moved, load) = shuffle_join(rows);
        println!("{name:7} shuffle:   {moved:6} rows moved, {}", show(load));
        let (moved, load) = broadcast_join(rows, &shops);
        println!("{name:7} broadcast: {moved:6} rows moved, {}", show(load));
    }
    println!("skewed  salted:                       {}", show(salted_join(&skewed, "s7", 8)));
}
