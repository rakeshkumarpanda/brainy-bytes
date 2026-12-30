//@note The coordinator sorts what it got and keeps the front. Python has heapq.nlargest for this step. A float has no complete order in Rust, so the sort uses total_cmp. The standard library has no random numbers, so a small generator called SplitMix64 is written out here.
// One index cut into 5 shards. How much work is page 1 of the results, and how much is page 1,000?
const SIZE: usize = 10; // results on one page

struct Random(u64);

impl Random {
    /// The next number from 0 to 1.
    fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
}

fn highest_first(mut scores: Vec<f64>) -> Vec<f64> {
    scores.sort_by(|a, b| b.total_cmp(a));
    scores
}

/// Returns the hits of one page and how many hits the shards had to send for it.
fn page(shards: &[Vec<f64>], number: usize) -> (Vec<f64>, usize) {
    let need = number * SIZE; // a shard cannot know which of its hits are too low
    let sent: Vec<f64> = shards.iter().flat_map(|hits| &hits[..need]).copied().collect();
    let count = sent.len();
    (highest_first(sent)[need - SIZE..need].to_vec(), count)
}

fn after(shards: &[Vec<f64>], score: f64) -> (Vec<f64>, usize) {
    let mut sent = Vec::new();
    for hits in shards {
        let from = hits.partition_point(|&s| s >= score); // the shard jumps there
        sent.extend_from_slice(&hits[from..from + SIZE]);
    }
    let count = sent.len();
    (highest_first(sent)[..SIZE].to_vec(), count)
}

fn main() {
    let mut random = Random(2);
    let shards: Vec<Vec<f64>> = (0..5).map(|_| highest_first((0..20_000).map(|_| random.next()).collect())).collect();
    let truth = highest_first(shards.concat());
    for number in [1, 10, 1000] {
        let (hits, sent) = page(&shards, number);
        let right = hits == truth[number * 10 - 10..number * 10];
        println!("page {number:5}: right {right}, hits sent by all shards {sent:6}");
    }
    let last = page(&shards, 999).0[SIZE - 1];
    let (hits, sent) = after(&shards, last);
    println!("page  1000 with a bookmark: right {}, hits sent {sent}", hits == truth[9990..10_000]);
}
