// 8.13 Object oriented design and patterns
// Program "props" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 props.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A list that counts how many dishes were ever added. First by lending out the inner list, then by composition.
use std::ops::{Deref, DerefMut};

#[derive(Default)]
struct CountingList {
    dishes: Vec<String>,
    added: usize,
}

impl CountingList {
    fn push(&mut self, dish: &str) {
        self.added += 1;
        self.dishes.push(dish.to_string());
    }
}

impl Deref for CountingList {
    type Target = Vec<String>;
    fn deref(&self) -> &Vec<String> {
        &self.dishes
    }
}

impl DerefMut for CountingList {
    fn deref_mut(&mut self) -> &mut Vec<String> {
        &mut self.dishes
    }
}

#[derive(Default)]
struct Menu {
    dishes: Vec<String>,
    added: usize,
}

impl Menu {
    fn add(&mut self, dish: &str) {
        self.added += 1;
        self.dishes.push(dish.to_string());
    }

    fn add_all(&mut self, dishes: &[&str]) {
        for dish in dishes {
            self.add(dish);
        }
    }

    fn len(&self) -> usize {
        self.dishes.len()
    }
}

fn main() {
    let mut a = CountingList::default();
    a.push("soup");
    a.extend(["rice".to_string(), "fish".to_string()]);
    a.insert(3, "cake".to_string());
    println!("inheritance: holds {} and counted {}", a.len(), a.added);

    let mut b = Menu::default();
    b.add("soup");
    b.add_all(&["rice", "fish", "cake"]);
    println!("composition: holds {} and counted {}", b.len(), b.added);
    a.clear(); // b.clear() does not compile: no method named `clear` found for struct `Menu`
    println!("can somebody clear the first one: {}", a.is_empty());
}
