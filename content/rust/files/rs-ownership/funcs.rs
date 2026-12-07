// 1.1 Ownership: the heart of Rust
// Example "funcs" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let s = String::from("hello");
    takes_ownership(s);              // s moves into the function
    // println!("{s}");              // would be error E0382

    let x = 5;
    makes_copy(x);                   // i32 is Copy, x is still usable
    println!("x is still {x}");

    let s2 = gives_ownership();      // the return value moves out to s2
    let s3 = takes_and_gives_back(s2);
    println!("s3 = {s3}");
}

fn takes_ownership(some_string: String) {
    println!("got {some_string}");
}   // some_string is dropped here and its memory freed

fn makes_copy(some_integer: i32) {
    println!("got {some_integer}");
}

fn gives_ownership() -> String {
    String::from("yours")
}

fn takes_and_gives_back(a_string: String) -> String {
    a_string                          // moves back out to the caller
}
