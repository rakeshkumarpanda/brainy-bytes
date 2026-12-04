// 1.6 Error handling: panic and Result
// Example "mainresult" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::error::Error;

fn total(prices: &[&str]) -> Result<u32, Box<dyn Error>> {
    let mut sum = 0;
    for p in prices {
        sum += p.parse::<u32>()?;     // ParseIntError becomes Box<dyn Error> through From
    }
    Ok(sum)
}

fn main() -> Result<(), Box<dyn Error>> {
    println!("total: {}", total(&["10", "25", "7"])?);
    println!("total: {}", total(&["10", "oops"])?);
    println!("never printed");
    Ok(())
}
