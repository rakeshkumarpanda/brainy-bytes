// 2.2 Data types: numbers, chars, tuples and arrays
// Example "chars" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let letter = 'z';
    let heart = '♥';
    let crab = '🦀';
    let is_rust_fun: bool = true;
    println!("{letter} {heart} {crab} {is_rust_fun}");
    println!("a char is {} bytes", std::mem::size_of::<char>());
    println!("crab as a number: {}", crab as u32);
    println!("'A' + 2 = {}", (b'A' + 2) as char);
    println!("is 7 a digit? {}", '7'.is_ascii_digit());
}
