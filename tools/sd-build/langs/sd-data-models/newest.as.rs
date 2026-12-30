//== starter
use std::collections::HashMap;

/// The key of a partition is the channel with the number of the bucket.
type Partitions = HashMap<(&'static str, u32), Vec<u32>>;

fn newest(partitions: &Partitions, channel: &'static str, bucket: u32, n: usize) -> (Vec<u32>, usize) {
    // your code here
    (vec![], 0)
}
//== solution
use std::collections::HashMap;

/// The key of a partition is the channel with the number of the bucket.
type Partitions = HashMap<(&'static str, u32), Vec<u32>>;

fn newest(partitions: &Partitions, channel: &'static str, bucket: u32, n: usize) -> (Vec<u32>, usize) {
    let (mut found, mut asked) = (vec![], 0);
    for b in (0..=bucket).rev() {
        if found.len() == n {
            break;
        }
        asked += 1;
        if let Some(rows) = partitions.get(&(channel, b)) {
            found.extend(rows.iter().rev().take(n - found.len()));
        }
    }
    (found, asked)
}
//== tests
newest(&HashMap::from([(("a", 2), vec![21, 22]), (("a", 1), vec![11, 12, 13])]), "a", 2, 3)
newest(&HashMap::from([(("a", 2), vec![21, 22, 23])]), "a", 2, 2)
newest(&HashMap::from([(("a", 0), vec![1])]), "a", 3, 5)
newest(&HashMap::from([(("b", 1), vec![5])]), "a", 1, 1)
