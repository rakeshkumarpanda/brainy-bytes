// 3.1 Smart pointers: Box, Rc and RefCell
// Example "cow" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::borrow::Cow;
use std::cell::Cell;

fn clean(input: &str) -> Cow<'_, str> {
    if input.contains(' ') {
        Cow::Owned(input.replace(' ', "_"))      // allocate only when we must change it
    } else {
        Cow::Borrowed(input)                     // otherwise just lend the original
    }
}

fn main() {
    for name in ["report.txt", "my report.txt"] {
        match clean(name) {
            Cow::Borrowed(s) => println!("{s}: borrowed, no copy"),
            Cow::Owned(s) => println!("{s}: owned, a new String"),
        }
    }
    let visits = Cell::new(0);                    // Cell: interior mutability for Copy values
    for _ in 0..3 {
        visits.set(visits.get() + 1);
    }
    println!("visits = {}", visits.get());
}
