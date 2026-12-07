// 3.1 Functions, statements and expressions
// Example "blocks" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let y = {
        let x = 3;
        x + 1                   // the block's value
    };
    println!("y = {y}");

    let marks = 72;
    let grade = if marks >= 90 { "A" } else if marks >= 60 { "B" } else { "C" };
    println!("grade {grade}");

    let nothing = ();          // what a block ending in ; gives back
    println!("{nothing:?}");
}
