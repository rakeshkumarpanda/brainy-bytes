// 1.5 Collections: Vec, String and HashMap
// Example "vec" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut v: Vec<i32> = Vec::new();
    v.push(5);
    v.push(6);
    v.push(7);
    let w = vec![1, 2, 3];                 // the vec! macro

    let third: &i32 = &w[2];               // indexing: panics if out of range
    println!("The third element is {third}");

    match w.get(10) {                      // get: returns an Option
        Some(x) => println!("found {x}"),
        None => println!("There is no element 10."),
    }

    for x in &mut v {                      // change every item in place
        *x *= 10;
    }
    for x in &v {
        print!("{x} ");
    }
    println!();
    println!("pop gives {:?}, v is now {v:?}", v.pop());
}
