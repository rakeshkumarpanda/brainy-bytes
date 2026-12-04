// 2.8 Patterns in depth
// Example "slices" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn describe(v: &[i32]) -> String {
    match v {
        [] => String::from("empty"),
        [one] => format!("just {one}"),
        [first, second] => format!("a pair: {first} and {second}"),
        [first, .., last] => format!("{} items from {first} to {last}", v.len()),
    }
}

fn main() {
    for v in [vec![], vec![7], vec![1, 2], vec![3, 1, 4, 1, 5]] {
        println!("{}", describe(&v));
    }
    if let [head, tail @ ..] = [10, 20, 30].as_slice() {
        println!("head {head}, tail {tail:?}");
    }
    let mut pair = (String::from("left"), 0);
    let (ref name, ref mut count) = pair;           // borrow parts instead of moving them
    *count += 1;
    println!("{name} {count}");
    println!("{pair:?}");
    pair.1 += 1;
}
