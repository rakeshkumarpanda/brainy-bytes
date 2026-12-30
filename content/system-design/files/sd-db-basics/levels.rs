// 3.1 Database basics for design
// Program "levels" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 levels.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How many pages must be read to find one row? A scan reads the whole table, an index one page per level.
const ROWS_PER_PAGE: u64 = 110; // rows of our customer table that fit into one page of 8 KB
const FAN_OUT: u64 = 200; // entries that fit into one page of the index

/// Writes 10000 as 10,000.
fn thousands(n: u64) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() {
    println!("        rows   pages in a scan   index levels   pages with the index");
    for rows in [1_000u64, 1_000_000, 1_000_000_000] {
        let scan = rows.div_ceil(ROWS_PER_PAGE); // divide and round up
        let (mut levels, mut reach) = (1, FAN_OUT);
        // every level multiplies the reach by the fan out
        while reach < rows {
            reach *= FAN_OUT;
            levels += 1;
        }
        println!("{:>12} {:>17} {levels:14} {:22}", thousands(rows), thousands(scan), levels + 1);
    }
}
