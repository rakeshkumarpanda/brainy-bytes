// 2.1 Variables, mutability and shadowing
// Example "retype" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let spaces = "   ";          // a piece of text
    let spaces = spaces.len();   // now a number: shadowing may change the type
    println!("there are {spaces} spaces");

    let mut total = 0;
    for price in [120, 45, 80] {
        total += price;
    }
    let total = total;           // freeze it: from here on total cannot change
    println!("bill total = {total}");
}
