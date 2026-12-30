// 1.4 Requirements, availability and scalability
// Program "bottleneck" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 bottleneck.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Adding app servers helps until something they share is full. Here they share one database.

/// Writes 10000 as 10,000.
fn thousands(x: f64) -> String {
    let n = x.round() as u32;
    if n < 1000 { n.to_string() } else { format!("{},{:03}", n / 1000, n % 1000) }
}

fn main() {
    let one_app = 500.0; // requests a second one app server can handle
    let database = 4_000.0; // queries a second the database can handle
    let queries_each = 2.0; // queries one request needs

    for cache_hit in [0.0, 0.8] {
        let db_limit = database / (queries_each * (1.0 - cache_hit)); // only cache misses reach the database
        println!("cache answers {:.0}% of the queries, so the database allows {} requests a second", cache_hit * 100.0, thousands(db_limit));
        for apps in [1, 2, 4, 8, 16, 32] {
            let wanted = f64::from(apps) * one_app;
            let served = thousands(wanted.min(db_limit));
            let full = if wanted > db_limit { "database" } else { "app servers" };
            println!("  {apps:2} app servers -> {served:>6} requests a second, limited by the {full}");
        }
    }
}
