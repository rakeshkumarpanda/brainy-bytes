// 5.4 Batch and stream processing
// Program "windows" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 windows.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

use std::collections::BTreeMap;

struct Sale {
    happened: &'static str,
    arrived: &'static str,
    rupees: u32,
}

const fn sale(happened: &'static str, arrived: &'static str, rupees: u32) -> Sale {
    Sale { happened, arrived, rupees }
}

const SALES: [Sale; 6] = [
    sale("10:01", "10:01", 5),
    sale("10:03", "10:04", 7),
    sale("10:04", "10:12", 9), // came late
    sale("10:06", "10:07", 3),
    sale("10:11", "10:13", 4),
    sale("10:13", "10:13", 6),
];

fn minutes(clock: &str) -> u32 {
    clock.split(':').fold(0, |sum, part| sum * 60 + part.parse::<u32>().expect("a time such as 10:01"))
}

fn clock(m: u32) -> String {
    format!("{}:{:02}", m / 60, m % 60)
}

fn tumbling(t: u32, size: u32) -> Vec<u32> {
    let start = t - t % size;
    vec![start]
}

fn sliding(t: u32, size: u32, slide: u32) -> Vec<u32> {
    let mut starts = vec![];
    let mut start = t - t % slide;
    while start > t - size {
        starts.push(start);
        start -= slide;
    }
    starts
}

fn count(which: fn(&Sale) -> &'static str, windows: impl Fn(u32) -> Vec<u32>) -> String {
    let mut total = BTreeMap::new();
    for sale in &SALES {
        for start in windows(minutes(which(sale))) {
            *total.entry(start).or_insert(0) += sale.rupees;
        }
    }
    total.iter().map(|(&start, rupees)| format!("{} {rupees}", clock(start))).collect::<Vec<_>>().join("  ")
}

/// A session ends when nothing happens for longer than the gap.
fn sessions(gap: u32) -> String {
    let mut sales = SALES.map(|sale| (minutes(sale.happened), sale.rupees));
    sales.sort();
    let mut found: Vec<(u32, u32, u32)> = vec![];
    for (t, rupees) in sales {
        match found.last_mut() {
            Some((_, to, sum)) if t - *to <= gap => {
                *to = t;
                *sum += rupees;
            }
            _ => found.push((t, t, rupees)),
        }
    }
    found.iter().map(|&(from, to, sum)| format!("{} to {} {sum}", clock(from), clock(to))).collect::<Vec<_>>().join("  ")
}

fn main() {
    println!("5 minutes, by arrival:    {}", count(|s| s.arrived, |t| tumbling(t, 5)));
    println!("5 minutes, by event time: {}", count(|s| s.happened, |t| tumbling(t, 5)));
    println!("10 minutes, every 5:      {}", count(|s| s.happened, |t| sliding(t, 10, 5)));
    println!("sessions, gap 2 minutes:  {}", sessions(2));
}
