//@note A BTreeMap gives the keys in order, which both copies need, because the hash of a box depends on the order of its lines. A hash is kept as the number u64 made of its first 8 bytes, and it is written with 16 digits when two of them are joined.
// Two copies of 4,096 keys. Three keys differ. How much must be sent to find them?
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet};

const LEAVES: u64 = 256;

fn h(text: &str) -> u64 {
    Sha256::digest(text).iter().take(8).fold(0, |number, byte| number << 8 | u64::from(*byte))
}

type Levels = Vec<Vec<u64>>;
type Boxes = Vec<Vec<String>>;

// level 0 is the top, the last level has 256 boxes
fn tree(data: &BTreeMap<String, String>) -> (Levels, Boxes) {
    let mut boxes = vec![vec![]; LEAVES as usize];
    for (key, value) in data {
        boxes[(h(key) % LEAVES) as usize].push(format!("{key}={value}"));
    }
    let mut level: Vec<u64> = boxes.iter().map(|lines| h(&lines.join("|"))).collect();
    let mut levels = vec![level.clone()];
    while level.len() > 1 {
        level = level.chunks(2).map(|pair| h(&format!("{:016x}{:016x}", pair[0], pair[1]))).collect();
        levels.insert(0, level.clone());
    }
    (levels, boxes)
}

fn main() {
    let one: BTreeMap<String, String> = (0..4096).map(|n| (format!("cart:{n}"), format!("value {n}"))).collect();
    let mut two = one.clone();
    two.insert("cart:77".into(), "old value".into());
    two.insert("cart:3001".into(), "old value".into());
    two.remove("cart:1500");

    let ((a, box_a), (b, box_b)) = (tree(&one), tree(&two));
    let (mut look, mut bad, mut asked) = (vec![0], vec![], 0); // begin with the single number at the top
    for (depth, (left, right)) in a.iter().zip(&b).enumerate() {
        asked += look.len();
        bad = look.iter().copied().filter(|i| left[*i] != right[*i]).collect();
        println!("level {depth}: {} numbers compared, {} differ", look.len(), bad.len());
        look = bad.iter().flat_map(|i| [2 * i, 2 * i + 1]).collect();
    }
    let sent: usize = bad.iter().map(|i| box_a[*i].len()).sum();
    println!("numbers compared in all: {asked}  keys sent: {sent} of {}", one.len());
    let mut found = BTreeSet::new();
    for i in bad {
        let left: BTreeSet<_> = box_a[i].iter().collect();
        let right: BTreeSet<_> = box_b[i].iter().collect();
        found.extend(left.symmetric_difference(&right).filter_map(|line| line.split('=').next()));
    }
    println!("the difference: {found:?}");
}
