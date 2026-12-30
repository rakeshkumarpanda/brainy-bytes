//== starter
fn edge_ttl(header: &str) -> i32 {
    // your code here
    -1
}
//== solution
use std::collections::HashMap;

fn edge_ttl(header: &str) -> i32 {
    let header = header.to_lowercase();
    let words: HashMap<&str, &str> = header.split(',').map(|part| part.trim().split_once('=').unwrap_or((part.trim(), ""))).collect();
    if ["private", "no-store", "no-cache"].iter().any(|word| words.contains_key(word)) {
        return 0;
    }
    let seconds = words.get("s-maxage").or(words.get("max-age"));
    seconds.and_then(|text| text.parse().ok()).unwrap_or(0)
}
//== tests
edge_ttl("public, max-age=10, s-maxage=60")
edge_ttl("Max-Age=300")
edge_ttl("private, max-age=600")
edge_ttl("max-age=60, no-cache")
edge_ttl("")
