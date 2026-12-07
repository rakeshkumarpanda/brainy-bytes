// 1.2 References, borrowing and slices
// Example "nll" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut s = String::from("hello");

    let r1 = &s;
    let r2 = &s;
    println!("{r1} and {r2}");
    // r1 and r2 are not used after this point, so their borrows end here

    let r3 = &mut s;                   // fine: no shared borrow is alive
    r3.push('!');
    println!("{r3}");
}
