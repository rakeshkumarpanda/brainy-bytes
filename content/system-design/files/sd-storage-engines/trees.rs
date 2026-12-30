// 3.3 Logs, LSM trees and B-trees
// Program "trees" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 trees.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How many levels does a tree of pages need, and what do the two kinds of engine write?
const PAGE: f64 = 8192.0;
const FULL: f64 = 0.7;

/// Writes 10000 as 10,000.
fn thousands(n: u64) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn levels(rows: u64, entry: u32) -> (u64, u32) {
    let per_page = (PAGE * FULL / f64::from(entry)) as u64; // entries that fit into one page
    let (mut pages, mut depth) = (rows, 0);
    while pages > 1 {
        pages = pages.div_ceil(per_page); // round up
        depth += 1;
    }
    (per_page, depth)
}

fn main() {
    for rows in [1_000_000, 1_000_000_000] {
        for entry in [20, 100] {
            let (fan, depth) = levels(rows, entry);
            println!("{:>13} rows, {entry:3} bytes per entry: {fan:3} per page, {depth} levels", thousands(rows));
        }
    }

    println!();
    let row = 100.0; // a small row of 100 bytes is changed
    let btree = 2.0 * PAGE + 2.0 * row; // worst case: the page in full in the log, and once in its place
    println!("B-tree, one lonely change in a page: {:.0} bytes written for each byte", btree / row);
    println!("B-tree, 40 changes in the same page: {:.0} bytes", (2.0 * PAGE + 40.0 * row) / (40.0 * row));
    let lsm = [1, 1, 2, 10, 10, 10]; // log, first file, small merge, then three levels of tenfold size
    println!("LSM tree with levels up to 512 GB:   {} bytes", lsm.iter().sum::<u32>());
}
