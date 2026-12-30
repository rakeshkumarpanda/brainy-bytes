// 7.5 Several regions and disaster recovery
// Program "cells" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// A bad release and a poisonous customer, with one big system and with ten cells.
use sha2::{Digest, Sha256};

fn cell_of(name: &str, cells: usize) -> usize {
    let hash = Sha256::digest(name);
    hash.iter().fold(0, |rest, &digit| (rest * 256 + usize::from(digit)) % cells)
}

fn main() {
    let customers: Vec<String> = (1..=5000).map(|i| format!("shop-{i}")).collect();

    for cells in [1, 10, 50] {
        let mut size = vec![0; cells];
        for name in &customers {
            size[cell_of(name, cells)] += 1;
        }
        let hit = size[cell_of("shop-777", cells)];
        let (smallest, largest) = size.iter().fold((5000, 0), |(low, high), n| (low.min(*n), high.max(*n)));
        println!("{cells:2} cells: smallest {smallest:4}, largest {largest:4} customers");
        let share = 100.0 * f64::from(hit) / 5000.0;
        println!("          shop-777 is poisonous and takes down {hit:4} of 5000 = {share:.1}%");
    }
}
