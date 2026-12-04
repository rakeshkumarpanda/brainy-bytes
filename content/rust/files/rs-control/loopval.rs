// 3.2 Control flow: if, match and loops
// Example "loopval" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut counter = 0;
    let result = loop {
        counter += 1;
        if counter == 10 {
            break counter * 2;      // break can carry a value out of loop
        }
    };
    println!("The result is {result}");
}
