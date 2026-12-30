// 8.3 Chat and presence
// Program "estimate" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 estimate.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Chat in numbers: asking all the time against keeping a line open.
const PEOPLE: f64 = 100_000_000.0; // write or read on a normal day
const ONLINE: f64 = 20_000_000.0; // have the app open at the same moment in the evening
const MESSAGES: f64 = 40.0; // sent by each person per day
const DAY: f64 = 86_400.0;

/// Writes 231481.48 as 231,481.
fn whole(x: f64) -> String {
    let n = x.round() as u64;
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", whole((n / 1000) as f64), n % 1000)
}

fn main() {
    let polls = ONLINE / 2.0; // everybody asks every 2 seconds
    let sent = PEOPLE * MESSAGES / DAY * 5.0; // busy hour
    println!("questions by polling  {:>12} per second, {} app servers", whole(polls), whole(polls / 3000.0));
    println!("messages              {:>12} per second in the busy hour", whole(sent));
    println!("questions without any news: {:.1}%", 100.0 * (1.0 - sent / polls));
    println!("open lines            {:>12} on {} gateways of 100,000 lines", whole(ONLINE), whole(ONLINE / 100_000.0));
    println!("signs of life         {:>12} per second, one per line every 30 seconds", whole(ONLINE / 30.0));
    let size = PEOPLE * MESSAGES * 200.0;
    println!("text per day          {:.1} TB, per year with 3 copies {} TB", size / 1e12, whole(size * 365.0 * 3.0 / 1e12));
}
