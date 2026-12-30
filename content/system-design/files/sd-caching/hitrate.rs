// 2.2 Caching patterns and failures
// Program "hitrate" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 hitrate.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// What a hit rate means for the user and for the database.

/// Writes 10000 as 10,000.
fn thousands(n: u32) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() {
    let requests = 10_000; // reads per second
    let (cache_ms, db_ms) = (1.0, 20.0); // one look in the cache, one query

    println!("hit rate   average time   queries per second at the database");
    for hit in [0, 50, 80, 90, 95, 99] {
        let miss = 100 - hit;
        // everybody pays the look, only misses pay the query
        let average = cache_ms + db_ms * miss as f64 / 100.0;
        let queries = requests * miss / 100;
        println!("{hit:4}%      {average:5.1} ms       {:>6}", thousands(queries));
    }
}
