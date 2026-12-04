// 3.6 Macros: code that writes code
// Example "recursive" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

macro_rules! max_of {
    ($x:expr) => { $x };
    ($x:expr, $($rest:expr),+) => {
        { let a = $x; let b = max_of!($($rest),+); if a > b { a } else { b } }
    };
}

macro_rules! count {
    () => { 0usize };
    ($head:tt $($tail:tt)*) => { 1usize + count!($($tail)*) };
}

fn main() {
    println!("max_of!(3) = {}", max_of!(3));
    println!("max_of!(4, 9, 2, 7) = {}", max_of!(4, 9, 2, 7));
    println!("count!(a b c d e) = {}", count!(a b c d e));
}
