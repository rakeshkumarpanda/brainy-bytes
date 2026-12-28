//== starter
fn page(lists: &[&[u32]], size: usize, before: Option<u32>) -> (Vec<u32>, Option<u32>) {
    // your code here
    (vec![], None)
}

// The tests print Some(91) as 91 and None as null. You do not have to change this.
fn show((posts, bookmark): (Vec<u32>, Option<u32>)) -> String {
    format!("({posts:?}, {})", bookmark.map_or("null".to_string(), |n| n.to_string()))
}
//== solution
use std::collections::BTreeSet;

fn page(lists: &[&[u32]], size: usize, before: Option<u32>) -> (Vec<u32>, Option<u32>) {
    let all: BTreeSet<u32> = lists.concat().into_iter().collect(); // sorted, and each number once
    let mut older = all.into_iter().rev().filter(|&n| before.is_none_or(|limit| n < limit));
    let out: Vec<u32> = older.by_ref().take(size).collect();
    let bookmark = older.next().and(out.last().copied()); // only if one more number is left
    (out, bookmark)
}

// The tests print Some(91) as 91 and None as null. You do not have to change this.
fn show((posts, bookmark): (Vec<u32>, Option<u32>)) -> String {
    format!("({posts:?}, {})", bookmark.map_or("null".to_string(), |n| n.to_string()))
}
//== tests
show(page(&[&[98, 91, 80], &[95, 90], &[99, 70]], 4, None))
show(page(&[&[98, 91, 80], &[95, 90], &[99, 70]], 4, Some(91)))
show(page(&[&[5, 4, 3], &[5, 4]], 2, None))
show(page(&[&[5, 4], &[5, 4]], 2, None))
show(page(&[], 3, None))
