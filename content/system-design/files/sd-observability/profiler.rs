// 7.1 Observability: seeing inside a running system
// Program "profiler" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 profiler.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A sampling profiler in a few lines. A second thread looks 200 times a second at what the first one is doing.
use std::collections::HashMap;
use std::hint::black_box;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering::Relaxed};
use std::{cmp::Reverse, thread, time::Duration, time::Instant};

const PLACES: [&str; 4] = ["", "report", "report > tax", "report > format_line"];
static HERE: AtomicUsize = AtomicUsize::new(0); // the place where the program is now
static DONE: AtomicBool = AtomicBool::new(false);

/// Runs a piece of work and tells the watcher where the program is meanwhile.
fn at<T>(place: usize, work: impl FnOnce() -> T) -> T {
    let before = HERE.swap(place, Relaxed);
    let result = work();
    HERE.store(before, Relaxed);
    result
}

fn tax(price: u32) -> u32 {
    (0..300).map(|i| price * i % 7).sum()
}

fn format_line(item: u32) -> String {
    let mut text = String::new();
    for letter in (0..400).map(|i| char::from(b'A' + ((item + i) % 26) as u8)) {
        text = format!("{text}{letter}"); // builds a text letter by letter, a slow habit
    }
    text
}

fn report(items: u32) -> usize {
    let mut total = 0;
    for item in 0..items {
        total += at(2, || tax(black_box(item))) as usize;
        total += at(3, || format_line(item)).len();
    }
    total
}

fn look() -> HashMap<&'static str, u32> {
    let mut seen = HashMap::new();
    while !DONE.load(Relaxed) {
        thread::sleep(Duration::from_millis(5));
        let place = HERE.load(Relaxed);
        if place > 0 {
            *seen.entry(PLACES[place]).or_insert(0) += 1;
        }
    }
    seen
}

fn main() {
    let watcher = thread::spawn(look);
    let start = Instant::now();
    while start.elapsed() < Duration::from_secs(2) {
        black_box(at(1, || report(50)));
    }
    DONE.store(true, Relaxed);
    let Ok(seen) = watcher.join() else { return };

    let total: u32 = seen.values().sum();
    println!("samples: about {}", (f64::from(total) / 100.0).round() * 100.0);
    let mut stacks: Vec<_> = seen.into_iter().collect();
    stacks.sort_by_key(|(_, n)| Reverse(*n));
    for (stack, n) in stacks {
        println!("{:4.0}%  {stack}", 100.0 * f64::from(n) / f64::from(total));
    }
}
