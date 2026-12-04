// 2.1 Variables, mutability and shadowing
// Example "shadow" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let x = 5;
    let x = x + 1;            // a new x that hides the old one
    {
        let x = x * 2;        // another x, only inside this block
        println!("The value of x in the inner scope is: {x}");
    }
    println!("The value of x is: {x}");
}
