//== starter
fn lru_hits(reads: &str, size: usize) -> usize {
    // your code here. Every letter of reads is one key, use reads.chars()
    0
}
//== solution
use std::collections::VecDeque;

fn lru_hits(reads: &str, size: usize) -> usize {
    if size == 0 {
        return 0;
    }
    let mut cache: VecDeque<char> = VecDeque::new(); // the oldest key is at the front
    let mut hits = 0;
    for key in reads.chars() {
        if let Some(at) = cache.iter().position(|&k| k == key) {
            hits += 1;
            cache.remove(at);
        } else if cache.len() == size {
            cache.pop_front();
        }
        cache.push_back(key); // used just now, so it stands at the back
    }
    hits
}
//== tests
lru_hits("ABCADEA", 3)
lru_hits("AABABCDABEFAB", 3)
lru_hits("ABAB", 1)
lru_hits("AAAA", 0)
