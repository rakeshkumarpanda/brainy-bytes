//== starter
struct Service {
    name: &'static str,
    exp: i32,
    push: Option<i32>,
    cache: Option<(i32, i32)>, // when it asked, and for how many seconds it remembers
}

fn windows(services: &[Service], revoked_at: i32) -> Vec<(i32, &'static str)> {
    // your code here
    vec![(-1, "?")]
}
//== solution
use std::cmp::Reverse;

struct Service {
    name: &'static str,
    exp: i32,
    push: Option<i32>,
    cache: Option<(i32, i32)>, // when it asked, and for how many seconds it remembers
}

fn windows(services: &[Service], revoked_at: i32) -> Vec<(i32, &'static str)> {
    let mut out: Vec<_> = services
        .iter()
        .map(|s| {
            let cache = s.cache.map(|(asked, seconds)| if asked >= revoked_at { revoked_at } else { asked + seconds });
            let end = s.exp.min(s.push.unwrap_or(s.exp)).min(cache.unwrap_or(s.exp));
            (0.max(end - revoked_at), s.name)
        })
        .collect();
    out.sort_by_key(|&(seconds, name)| (Reverse(seconds), name));
    out
}
//== tests
windows(&[Service { name: "orders", exp: 600, push: None, cache: None }, Service { name: "mail", exp: 600, push: Some(102), cache: None }], 100)
windows(&[Service { name: "a", exp: 600, push: None, cache: Some((90, 30)) }, Service { name: "b", exp: 110, push: None, cache: Some((90, 30)) }], 100)
windows(&[Service { name: "a", exp: 600, push: None, cache: Some((100, 30)) }, Service { name: "b", exp: 50, push: None, cache: None }], 100)
windows(&[Service { name: "a", exp: 600, push: None, cache: Some((20, 30)) }], 100)
windows(&[], 5)
