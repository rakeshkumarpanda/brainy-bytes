//@note Rust has no inheritance. Some programs imitate it with the trait Deref, which lends out all methods of the inner Vec, and then the same accident happens. That is why the Rust guidelines keep Deref for smart pointers.
//@varies Whether a method exists is decided by the compiler, so the last line clears the first list for real, and the same call on the second does not compile.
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

//@ With these two, every method of Vec can be called on a CountingList.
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
    //@ These two methods of Vec do not pass through our push.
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
