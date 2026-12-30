// 8.1 URL shortener and pastebin
// Program "estimate" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 estimate.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The shortener in numbers. Everything in the first block is an assumption that you should say aloud.
const NEW_LINKS_A_MONTH: f64 = 100_000_000.0;
const CLICKS_PER_LINK: f64 = 100.0;
const BYTES_PER_LINK: f64 = 500.0;
const YEARS: f64 = 5.0;

const DAY: f64 = 86_400.0;

/// Writes 19290.1 as 19,290.
fn whole(x: f64) -> String {
    let n = x.round() as u64;
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", whole((n / 1000) as f64), n % 1000)
}

/// Writes a large number as 9.16e+08, which is 9.16 with the point moved by 8 places.
fn scientific(x: f64) -> String {
    let power = x.log10().floor() as i32;
    format!("{:.2}e+{power:02}", x / 10f64.powi(power))
}

fn main() {
    let writes = NEW_LINKS_A_MONTH / (30.0 * DAY);
    let reads = writes * CLICKS_PER_LINK;
    let links = NEW_LINKS_A_MONTH * 12.0 * YEARS;
    println!("new links   {:>8} per second", whole(writes));
    println!("clicks      {:>8} per second, {} in the busy hour", whole(reads), whole(reads * 5.0));
    println!("links kept  {:>8} billion after {YEARS} years, {:.0} TB", whole(links / 1e9), links * BYTES_PER_LINK / 1e12);
    println!();
    println!("length   possible codes   used after five years   one guess in ... is right");
    for length in [5, 6, 7, 8, 11] {
        let codes = 62f64.powi(length);
        let used = links / codes;
        let guess = if used >= 1.0 { "every one".to_string() } else { whole(1.0 / used) };
        println!("{length:6}   {:>14}   {:20.4}%   {guess}", scientific(codes), 100.0 * used.min(1.0));
    }
}
