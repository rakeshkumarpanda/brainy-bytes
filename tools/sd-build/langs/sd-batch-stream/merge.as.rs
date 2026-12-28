//== starter
/// A row is a pair of the key and the value.
type Row = (u32, char);

fn merge_join(left: &[Row], right: &[Row]) -> Vec<(u32, char, char)> {
    // your code here
    vec![]
}
//== solution
use std::cmp::Ordering;

/// A row is a pair of the key and the value.
type Row = (u32, char);

fn merge_join(left: &[Row], right: &[Row]) -> Vec<(u32, char, char)> {
    let (mut result, mut i, mut j) = (vec![], 0, 0);
    while i < left.len() && j < right.len() {
        let key = left[i].0;
        match key.cmp(&right[j].0) {
            Ordering::Less => i += 1,
            Ordering::Greater => j += 1,
            Ordering::Equal => {
                let first = j; // the group of the right side goes from first to j
                while j < right.len() && right[j].0 == key {
                    j += 1;
                }
                while i < left.len() && left[i].0 == key {
                    result.extend(right[first..j].iter().map(|&(_, value)| (key, left[i].1, value)));
                    i += 1;
                }
            }
        }
    }
    result
}
//== tests
merge_join(&[(1, 'a'), (2, 'b')], &[(1, 'x'), (3, 'z')])
merge_join(&[(1, 'a'), (1, 'b')], &[(1, 'x'), (1, 'y')])
merge_join(&[(2, 'a')], &[(1, 'x'), (2, 'y'), (2, 'z'), (5, 'q')])
merge_join(&[], &[(1, 'x')])
merge_join(&[(1, 'a'), (3, 'c'), (3, 'd')], &[(2, 'x'), (3, 'y')])
