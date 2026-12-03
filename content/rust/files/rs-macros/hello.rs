// 3.6 Macros: code that writes code
// Example "hello" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

macro_rules! greet {
    () => {
        println!("Hello from a macro!")
    };
    ($name:expr) => {
        println!("Hello, {}!", $name)
    };
}

fn main() {
    greet!();             // matches the first rule
    greet!("Asha");       // matches the second rule
    greet!(String::from("Ravi") + " and Meera");   // any expression works
}
