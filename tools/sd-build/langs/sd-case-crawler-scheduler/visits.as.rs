//== starter
fn visits(pages: &[&'static str], gap: u32) -> Vec<(u32, &'static str)> {
    // your code here
    vec![(99, "?")]
}
//== solution
use std::collections::HashMap;

fn visits(pages: &[&'static str], gap: u32) -> Vec<(u32, &'static str)> {
    let mut left = pages.to_vec();
    let mut rested = HashMap::new();
    let mut out = Vec::new();
    let mut now = 0;
    // for each page the second at which it could begin. The place in the list decides among equals
    while let Some((at, i)) = (0..left.len()).map(|i| (now.max(*rested.get(left[i]).unwrap_or(&0)), i)).min() {
        let site = left.remove(i);
        out.push((at, site));
        rested.insert(site, at + gap);
        now = at + 1;
    }
    out
}
//== tests
visits(&["a", "a", "b"], 5)
visits(&["a", "a", "b", "b", "c"], 3)
visits(&["a", "a"], 1)
visits(&[], 5)
