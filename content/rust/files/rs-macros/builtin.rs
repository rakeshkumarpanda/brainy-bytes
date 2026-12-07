// 3.6 Macros: code that writes code
// Example "builtin" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug, Clone, PartialEq, Default)]
struct Settings {
    volume: u8,
    dark_mode: bool,
    name: String,
}

fn main() {
    let a = Settings::default();               // from derive(Default)
    let mut b = a.clone();                     // from derive(Clone)
    b.volume = 7;
    println!("{a:?}");                         // from derive(Debug)
    println!("a == b: {}", a == b);            // from derive(PartialEq)
    println!("{}", concat!("built from ", "three ", "pieces"));
    println!("this is line {} of {}", line!(), file!());
    let total = dbg!(b.volume * 2) + 1;        // dbg! prints to stderr and gives the value back
    println!("total {total}");
}
