// 2.6 Iterators: lazy chains of work
// Example "three" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut names = vec![String::from("asha"), String::from("ravi")];

    for n in names.iter() {            // &String: look
        print!("{n} ");
    }
    println!();
    for n in names.iter_mut() {        // &mut String: change
        n.make_ascii_uppercase();
    }
    println!("{names:?}");
    for n in names.into_iter() {       // String: take ownership
        let owned: String = n;
        print!("{} ", owned.len());
    }
    println!();
    // names cannot be used here: into_iter consumed it
}
