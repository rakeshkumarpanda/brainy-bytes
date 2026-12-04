// 5.5 Rust careers and the road ahead
// Example "plan" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    // (part of the course, hours with labs)
    let parts = [("Foundations", 18), ("Ownership", 24), ("Abstractions", 32), ("Backend chapters", 32), ("Project", 20)];
    let per_week: u32 = 8;

    let mut total: u32 = 0;
    for (name, hours) in parts {
        total += hours;
        let week = total.div_ceil(per_week);   // round up: a part ends in the week its last hour falls
        println!("{name:<17} {hours:>3} h, finished in week {week}");
    }
    println!("total {total} hours, {} weeks at {per_week} hours a week", total.div_ceil(per_week));
}
