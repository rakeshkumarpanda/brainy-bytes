// 8.16 Mock interviews and the final exam
// Program "meter" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 meter.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Usage of one customer in March, as it reaches the billing system. Each report has its own id.
use std::collections::HashSet;

/// Id, day of use, calls, day of arrival. Day 32 is the 1st of April.
type Report = (&'static str, u32, u32, u32);

const REPORTS: [Report; 8] = [
    ("a1", 3, 4000, 3),
    ("a2", 9, 2500, 9),
    ("a2", 9, 2500, 9), // a2 is sent twice after a timeout
    ("a3", 17, 6000, 17),
    ("a4", 30, 1500, 32), // a4 was stuck for two days
    ("a5", 31, 3000, 31),
    ("a6", 12, 800, 41), // a6 comes from a server that was down
    ("a5", 31, 3000, 33),
];
const PRICE: u32 = 2; // euros for 1,000 calls
const REAL: u32 = 4000 + 2500 + 6000 + 1500 + 3000 + 800;

fn bill(reports: &[Report], closes: u32, by_id: bool) -> (u32, u32) {
    let mut seen = HashSet::new();
    let (mut march, mut later) = (0, 0);
    for (id, _used, calls, came) in reports {
        let is_new = seen.insert(id);
        if by_id && !is_new {
            continue;
        }
        if *came <= closes {
            march += calls;
        } else {
            later += calls;
        }
    }
    (march, later)
}

fn euros(calls: u32) -> f64 {
    f64::from(calls * PRICE) / 1000.0
}

/// Puts a comma before the last three digits.
fn show(n: u32) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", n / 1000, n % 1000) }
}

fn main() {
    for (name, closes, by_id) in [("count each report", 31, false), ("count each id once", 31, true), ("and wait three days", 34, true)] {
        let (march, later) = bill(&REPORTS, closes, by_id);
        println!(
            "{name:20} March {:>6} calls, {:5.2} euros, after closing {:>5}, together {:>6}",
            show(march),
            euros(march),
            show(later),
            show(march + later)
        );
    }
    println!("{:20}       {:>6} calls, {:5.2} euros", "really used", show(REAL), euros(REAL));
}
