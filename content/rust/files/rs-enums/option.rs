// 1.4 Enums, Option and match
// Example "option" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn plus_one(x: Option<i32>) -> Option<i32> {
    match x {
        None => None,
        Some(i) => Some(i + 1),
    }
}

fn main() {
    let five = Some(5);
    let six = plus_one(five);
    let none = plus_one(None);
    println!("{six:?} {none:?}");

    let names = ["Asha", "Ravi"];
    let found = names.iter().position(|&n| n == "Ravi");   // Option<usize>
    println!("Ravi is at {found:?}, Meera is at {:?}", names.iter().position(|&n| n == "Meera"));
    println!("or a default: {}", found.unwrap_or(0));
}
