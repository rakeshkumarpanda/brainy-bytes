// 3.1 Smart pointers: Box, Rc and RefCell
// Example "deref" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::ops::Deref;

struct MyBox<T>(T);

impl<T> MyBox<T> {
    fn new(x: T) -> MyBox<T> {
        MyBox(x)
    }
}

impl<T> Deref for MyBox<T> {
    type Target = T;
    fn deref(&self) -> &Self::Target {
        &self.0
    }
}

fn hello(name: &str) {
    println!("Hello, {name}!");
}

fn main() {
    let x = 5;
    let y = MyBox::new(x);
    assert_eq!(5, *y);                     // *y is really *(y.deref())
    let m = MyBox::new(String::from("Rust"));
    hello(&m);                             // &MyBox<String> -> &String -> &str
    println!("deref coercion worked");
}
