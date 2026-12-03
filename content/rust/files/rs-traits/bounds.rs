// 2.3 Traits: shared behaviour
// Example "bounds" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fmt::{Debug, Display};

fn show_both(a: &impl Display, b: &impl Display) {      // impl Trait
    println!("{a} and {b}");
}

fn biggest<T: PartialOrd + Copy>(list: &[T]) -> T {      // two bounds with +
    let mut big = list[0];
    for &x in list {
        if x > big {
            big = x;
        }
    }
    big
}

fn report<T, U>(t: &T, u: &U) -> String                  // a where clause
where
    T: Display + Clone,
    U: Clone + Debug,
{
    format!("{t} / {u:?}")
}

fn evens(limit: u32) -> impl Iterator<Item = u32> {      // return impl Trait
    (0..limit).filter(|n| n % 2 == 0)
}

fn main() {
    show_both(&5, &"five");
    println!("{}", biggest(&[3, 9, 4]));
    println!("{}", report(&"label", &vec![1, 2]));
    let v: Vec<u32> = evens(10).collect();
    println!("{v:?}");
}
