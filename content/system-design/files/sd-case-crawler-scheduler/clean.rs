// 8.9 Design a web crawler and a job scheduler
// Program "clean" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 clean.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Six spellings, and how many pages are really behind them.
use std::collections::HashSet;

const NOISE: [&str; 4] = ["utm_source", "utm_medium", "sessionid", "ref"]; // parts that never change the page

/// A relative link becomes a full address.
fn join(page: &str, link: &str) -> String {
    if link.contains("://") {
        return link.to_string();
    }
    let mut folder: Vec<&str> = page.trim_end_matches('/').split('/').collect();
    let mut rest = link;
    while let Some(shorter) = rest.strip_prefix("../") {
        folder.pop(); // one folder up
        rest = shorter;
    }
    format!("{}/{rest}", folder.join("/"))
}

fn clean(link: &str) -> String {
    let full = join("https://shop.example/tea/", link);
    let full = full.split('#').next().unwrap_or(""); // the part after # is dropped
    let (address, query) = full.split_once('?').unwrap_or((full, ""));
    let (scheme, rest) = address.split_once("://").unwrap_or(("http", address));
    let (host, path) = rest.split_once('/').unwrap_or((rest, ""));
    let usual_port = if scheme == "https" { ":443" } else { ":80" };
    let host = host.to_lowercase();
    let host = host.strip_suffix(usual_port).unwrap_or(&host);

    let name = |part: &str| part.split('=').next().unwrap_or("").to_string();
    let mut parts: Vec<&str> = query.split('&').filter(|part| !part.is_empty() && !NOISE.contains(&name(part).as_str())).collect();
    parts.sort();
    let mark = if parts.is_empty() { "" } else { "?" };
    format!("{scheme}://{host}/{path}{mark}{}", parts.join("&"))
}

fn main() {
    let links = [
        "green?size=2&colour=red",
        "https://SHOP.example/tea/green?colour=red&size=2",
        "https://shop.example:443/tea/green?size=2&colour=red&utm_source=mail",
        "green?size=2&colour=red#price",
        "../coffee",
        "http://shop.example/coffee",
    ];
    let mut seen = HashSet::new();
    for link in links {
        let address = clean(link);
        println!("{} {address}", if seen.contains(&address) { "seen" } else { "new " });
        seen.insert(address);
    }
    println!("{} links, {} addresses", links.len(), seen.len());
}
