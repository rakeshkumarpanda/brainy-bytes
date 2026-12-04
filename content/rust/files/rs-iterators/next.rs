// 2.6 Iterators: lazy chains of work
// Example "next" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let v1 = vec![1, 2, 3];
    let mut it = v1.iter();            // must be mut: next changes its position
    println!("{:?}", it.next());
    println!("{:?}", it.next());
    println!("{:?}", it.next());
    println!("{:?}", it.next());       // the end
    let total: i32 = v1.iter().sum();  // a consuming adaptor
    println!("sum = {total}, v1 still usable: {v1:?}");
}
