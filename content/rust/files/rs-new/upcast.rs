// 5.4 What is new in Rust
// Example "upcast" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

trait Animal {
    fn name(&self) -> String;
}

trait Pet: Animal {          // every Pet is also an Animal
    fn owner(&self) -> String;
}

struct Dog;
struct Cat;

impl Animal for Dog { fn name(&self) -> String { "Bruno the dog".into() } }
impl Pet for Dog { fn owner(&self) -> String { "Asha".into() } }
impl Animal for Cat { fn name(&self) -> String { "Kitty the cat".into() } }
impl Pet for Cat { fn owner(&self) -> String { "Ravi".into() } }

fn vet_checkup(a: &dyn Animal) {      // the vet only needs an Animal
    println!("vet sees {}", a.name());
}

fn main() {
    let pets: Vec<Box<dyn Pet>> = vec![Box::new(Dog), Box::new(Cat)];
    for p in &pets {
        println!("{} belongs to {}", p.name(), p.owner());
        vet_checkup(p.as_ref());     // Rust 1.86: &dyn Pet upcasts to &dyn Animal
    }
    let first: Box<dyn Animal> = pets.into_iter().next().unwrap();   // Box upcasts too
    println!("kept {}", first.name());
}
