// 2.2 Data types: numbers, chars, tuples and arrays
// Example "cast" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let big: i32 = 300;
    let small = big as u8;           // keeps only the low 8 bits: 300 - 256
    println!("300 as u8 = {small}");
    let f = 9.99_f64;
    println!("9.99 as i32 = {}", f as i32);       // drops the fraction
    println!("-1 as u8 = {}", -1_i32 as u8);
    println!("1e10 as u8 = {}", 1e10_f64 as u8);  // floats saturate
    let safe: Result<u8, _> = u8::try_from(big);
    println!("u8::try_from(300) = {safe:?}");
    let ok = u8::try_from(200_i32).unwrap();
    println!("u8::try_from(200) = {ok}");
}
