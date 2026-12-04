// 5.2 Idiomatic design patterns
// Example "convert" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Percent(u8);

impl TryFrom<i32> for Percent {
    type Error = String;
    fn try_from(v: i32) -> Result<Self, Self::Error> {
        if (0..=100).contains(&v) { Ok(Percent(v as u8)) } else { Err(format!("{v} is not between 0 and 100")) }
    }
}

impl FromStr for Percent {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, Self::Err> {
        let n: i32 = s.trim_end_matches('%').parse().map_err(|_| format!("{s} is not a number"))?;
        Percent::try_from(n)
    }
}

fn main() {
    println!("{:?}", Percent::try_from(75));
    println!("{:?}", Percent::try_from(140));
    let p: Result<Percent, _> = "30%".parse();       // parse uses FromStr
    println!("{p:?}");
    println!("{:?}", "lots".parse::<Percent>());
    let big: i64 = 7i32.into();                      // From is free when it cannot fail
    println!("{big}");
}
