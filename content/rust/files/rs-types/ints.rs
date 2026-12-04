// 2.2 Data types: numbers, chars, tuples and arrays
// Example "ints" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let age: u8 = 12;              // 0 to 255
    let temperature: i32 = -7;     // the default integer
    let population: u64 = 1_428_627_663;
    let big: i128 = 170_141_183_460_469_231_731_687_303_715_884_105_727;
    println!("{age} {temperature} {population}");
    println!("i128 max = {big}");
    println!("u8 range: {} to {}", u8::MIN, u8::MAX);
    println!("i8 range: {} to {}", i8::MIN, i8::MAX);
    println!("hex {} octal {} binary {} byte {}", 0xff, 0o77, 0b1111_0000, b'A');
}
