// 3.6 Macros: code that writes code
// Example "hygiene" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

macro_rules! double_it {
    ($e:expr) => {{
        let x = 2;          // this x belongs to the macro
        $e * x
    }};
}

macro_rules! bad_square {
    ($e:expr) => { $e * $e };
}

fn main() {
    let x = 10;
    println!("double_it!(x) = {}", double_it!(x));    // our x, not the macro's
    let mut calls = 0;
    let mut next = || { calls += 1; 3 };
    println!("bad_square!(next()) = {}", bad_square!(next()));
    println!("next() was called {calls} times");     // the expression ran twice
}
