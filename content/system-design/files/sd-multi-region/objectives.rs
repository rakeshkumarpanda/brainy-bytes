// 7.5 Several regions and disaster recovery
// Program "objectives" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 objectives.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The two numbers of a recovery, worked out from the clock on the wall.

/// Minutes since midnight.
const fn at(hours: u32, minutes: u32) -> u32 {
    hours * 60 + minutes
}

const LAST_BACKUP: u32 = at(2, 0);
const DISASTER: u32 = at(13, 20);
const NOTICED: u32 = at(13, 35);
const DECIDED: u32 = at(14, 10);
const DATA_GB: u32 = 720;
const MB_PER_S: u32 = 100;
const CHECKING_MIN: u32 = 30;

fn main() {
    let lost = DISASTER - LAST_BACKUP;
    let copy = DATA_GB * 1000 / MB_PER_S / 60;
    let parts = [
        ("until noticed", NOTICED - DISASTER),
        ("until decided", DECIDED - NOTICED),
        ("copying", copy),
        ("checking", CHECKING_MIN),
    ];
    let closed: u32 = parts.iter().map(|(_, minutes)| minutes).sum();
    println!("work lost: {:.1} hours", f64::from(lost) / 60.0);
    for (name, minutes) in parts {
        println!("  {name:14} {minutes:5} min");
    }
    println!("closed for: {:.1} hours", f64::from(closed) / 60.0);
    println!("promise of 1 hour lost work kept:  {}", lost <= 60);
    println!("promise of 4 hours closed kept:    {}", closed <= 240);
}
