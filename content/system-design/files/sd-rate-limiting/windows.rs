// 2.6 Rate limiting and load shedding
// Program "windows" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 windows.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The same requests under three rules. The limit is 5 requests per 60 seconds.
use std::collections::{HashMap, VecDeque};

const LIMIT: usize = 5;
const WINDOW: i32 = 60;

type Rule = Box<dyn FnMut(i32) -> bool>;

fn fixed() -> Rule {
    let mut count: HashMap<i32, usize> = HashMap::new(); // one number for each minute
    Box::new(move |t| {
        let now = count.entry(t / WINDOW).or_default();
        *now += 1;
        *now <= LIMIT
    })
}

fn log() -> Rule {
    let mut times: VecDeque<i32> = VecDeque::new(); // one time for each request
    Box::new(move |t| {
        while times.front().is_some_and(|&first| first <= t - WINDOW) {
            times.pop_front(); // forget what is older than 60 seconds
        }
        if times.len() >= LIMIT {
            return false;
        }
        times.push_back(t);
        true
    })
}

fn two_counters() -> Rule {
    let mut count: HashMap<i32, usize> = HashMap::new();
    Box::new(move |t| {
        let (slot, inside) = (t / WINDOW, t % WINDOW);
        let share = (WINDOW - inside) as f64 / WINDOW as f64; // how much of the last minute still counts
        let before = count.get(&(slot - 1)).copied().unwrap_or(0);
        let now = count.entry(slot).or_default();
        let estimate = before as f64 * share + *now as f64;
        if estimate >= LIMIT as f64 {
            return false;
        }
        *now += 1;
        true
    })
}

fn main() {
    let arrivals = [50, 52, 54, 56, 58, 61, 63, 65, 67, 69, 112, 118]; // seconds
    let seconds: Vec<String> = arrivals.iter().map(|t| format!("{t:3}")).collect();
    println!("second        {}", seconds.join(" "));
    for (name, mut allow) in [("fixed", fixed()), ("log", log()), ("two_counters", two_counters())] {
        let marks: Vec<&str> = arrivals.iter().map(|&t| if allow(t) { "  +" } else { "  ." }).collect();
        println!("{name:13} {}", marks.join(" "));
    }
}
