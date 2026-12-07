// 2.5 Closures: functions that capture
// Example "capture" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let list = vec![1, 2, 3];
    let only_borrows = || println!("From closure: {list:?}");
    println!("Before calling: {list:?}");     // fine: the closure only reads
    only_borrows();
    println!("After calling: {list:?}");

    let mut list2 = vec![1, 2, 3];
    let mut borrows_mutably = || list2.push(7);
    // println!("{list2:?}");                 // error here: list2 is mutably borrowed
    borrows_mutably();
    borrows_mutably();
    println!("After calling: {list2:?}");     // the borrow ended at the last call
}
