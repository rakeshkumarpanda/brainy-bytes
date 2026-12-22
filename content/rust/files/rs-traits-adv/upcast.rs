// 2.9 Advanced traits
// Example "upcast" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::any::Any;
use std::fmt::Debug;

// Trait upcasting (stable since Rust 1.86): a &dyn Pet can be used as a &dyn Animal
trait Animal: Debug {
    fn sound(&self) -> &'static str;
}
trait Pet: Animal {
    fn name(&self) -> &str;
}

#[derive(Debug)]
struct Dog { name: String }
impl Animal for Dog { fn sound(&self) -> &'static str { "woof" } }
impl Pet for Dog { fn name(&self) -> &str { &self.name } }

fn speak(a: &dyn Animal) { println!("{:?} says {}", a, a.sound()); }

fn main() {
    let p: Box<dyn Pet> = Box::new(Dog { name: "Moti".into() });
    println!("pet name: {}", p.name());
    speak(&*p);                                 // upcast from dyn Pet to dyn Animal

    // Any: find the real type behind a trait object at run time
    let things: Vec<Box<dyn Any>> = vec![Box::new(5_i32), Box::new("chai"), Box::new(2.5_f64)];
    for t in &things {
        if let Some(n) = t.downcast_ref::<i32>() { println!("an i32: {n}"); }
        else if let Some(s) = t.downcast_ref::<&str>() { println!("a &str: {s}"); }
        else { println!("something else"); }
    }
}
