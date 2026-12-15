// 2.9 Advanced traits
// Example "dynbad" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

trait Cloner {
    fn duplicate(&self) -> Self;     // returns Self: the vtable cannot know the size
}

impl Cloner for String {
    fn duplicate(&self) -> Self { self.clone() }
}

fn main() {
    let items: Vec<Box<dyn Cloner>> = vec![Box::new(String::from("chai"))];
    println!("{}", items.len());
}
