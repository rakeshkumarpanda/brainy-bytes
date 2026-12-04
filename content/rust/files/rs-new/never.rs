// 5.4 What is new in Rust
// Example "never" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

// The never type ! is stable since Rust 1.100. It is the type of a value that can never exist.
fn digits(s: &str) -> Result<usize, !> {
    Ok(s.chars().filter(|c| c.is_ascii_digit()).count())
}

fn stop(why: &str) -> ! {
    panic!("{why}")
}

fn main() {
    let Ok(n) = digits("order 4521");   // Err can never happen, so no match is needed
    println!("digits in the order: {n}");

    let marks = [72, 45, 90];
    let second: u32 = match marks.get(1) {
        Some(&m) => m,
        None => stop("no second mark"),   // ! fits where a u32 is expected
    };
    println!("second mark: {second}");

    println!("Result<u32, !> takes {} bytes", size_of::<Result<u32, !>>());
    println!("Result<u32, String> takes {} bytes", size_of::<Result<u32, String>>());
}
