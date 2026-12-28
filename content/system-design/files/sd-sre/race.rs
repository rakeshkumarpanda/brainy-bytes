// 7.2 SLOs, incidents and postmortems
// Program "race" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 race.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two workers bring address plans to DNS, and one of them is slow. A model of the fault, not the real program.
use std::collections::BTreeMap;

fn run(check_when_writing: bool) {
    // plan 4 is the newest
    let mut plans: BTreeMap<u32, [String; 2]> =
        (1..=4).map(|n| (n, [format!("10.0.{n}.1"), format!("10.0.{n}.2")])).collect();
    let mut active = 1; // plan 1 is in use

    // The slow worker takes plan 2. It checks once that this is newer than the active one, and is held up.
    let slow = 2;
    let mut allowed = slow > active;
    println!("slow worker : plan 2 is newer than plan {active} -> {allowed}");

    active = 4; // the quick worker brings the newest plan
    println!("quick worker: plan 4 is active");

    // The slow worker goes on. Its permission is old by now.
    if check_when_writing {
        allowed = slow > active; // look again in the same step as the write
    }
    if allowed {
        active = slow;
    }
    let word = if allowed { "writes plan 2" } else { "plan 2 is refused" };
    println!("slow worker : {word} -> active plan {active}");

    // the quick worker tidies up old plans
    plans.retain(|&n, _| n >= 4 - 1 || check_when_writing && n == active);
    println!("clean up    : plans left {:?}", plans.keys().collect::<Vec<_>>());
    match plans.get(&active) {
        Some(addresses) => println!("DNS answers : {addresses:?}"),
        None => println!("DNS answers : nothing, the record is empty"),
    }
}

fn main() {
    println!("checked only at the start");
    run(false);
    println!("checked in the moment of writing");
    run(true);
}
