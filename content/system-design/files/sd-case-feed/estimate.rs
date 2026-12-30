// 8.2 News feed and notifications
// Program "estimate" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 estimate.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The feed in numbers: is it cheaper to deliver every post or to collect at every reading?
const PEOPLE: f64 = 100_000_000.0; // open the app on a normal day
const OPENS: f64 = 10.0; // feeds opened by each of them per day
const POSTS: f64 = 20_000_000.0; // new posts per day
const FOLLOWERS: f64 = 200.0; // on average
const FOLLOWS: f64 = 200.0;
const DAY: f64 = 86_400.0;

/// Writes 11574.07 as 11,574.
fn whole(x: f64) -> String {
    let n = x.round() as u64;
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", whole((n / 1000) as f64), n % 1000)
}

fn line(name: &str, per_second: f64) {
    println!("{name:17} {:>12} per second, {:>12} in the busy hour", whole(per_second), whole(per_second * 5.0));
}

fn main() {
    let reads = PEOPLE * OPENS / DAY;
    let writes = POSTS / DAY;
    let deliver = writes * FOLLOWERS;
    let collect = reads * FOLLOWS;
    line("feeds opened", reads);
    line("new posts", writes);
    line("deliver: writes", deliver);
    line("collect: looks", collect);
    println!("collecting is {:.0} times as much work", collect / deliver);
    println!("stored feeds      {:.2} TB for 800 entries of 16 bytes each", PEOPLE * 800.0 * 16.0 / 1e12);
}
