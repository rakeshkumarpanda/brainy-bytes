//== starter
fn upstream_queries(lookups: &[(u32, &str)], ttl: u32) -> u32 {
    // your code here. Every lookup is a pair of the second and the name
    99
}
//== solution
use std::collections::HashMap;

fn upstream_queries(lookups: &[(u32, &str)], ttl: u32) -> u32 {
    let mut expires = HashMap::new();
    let mut count = 0;
    for &(second, name) in lookups {
        if expires.get(name).is_some_and(|&until| second < until) {
            continue;
        }
        expires.insert(name, second + ttl);
        count += 1;
    }
    count
}
//== tests
upstream_queries(&[(0, "a"), (1, "a"), (3, "b"), (4, "a"), (6, "a"), (7, "b"), (12, "a")], 5)
upstream_queries(&[(0, "a"), (59, "a"), (60, "a")], 60)
upstream_queries(&[], 30)
upstream_queries(&[(0, "x"), (0, "y"), (0, "x")], 1)
