// 2.1 Packages, crates and modules
// Example "use" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::collections::HashMap;
use std::fmt::Result;
use std::io::Result as IoResult;               // rename to avoid a clash
use std::{cmp::Ordering, mem};                 // nested paths

mod shapes {
    pub mod circle {
        pub fn area(r: f64) -> f64 {
            std::f64::consts::PI * r * r
        }
    }
    pub use self::circle::area as circle_area; // re-export under a new name
}

use shapes::circle;                            // bring the module, call circle::area

fn check() -> Result {
    Ok(())
}

fn read() -> IoResult<u8> {
    Ok(7)
}

fn main() {
    let mut map = HashMap::new();
    map.insert(1, 2);
    println!("{map:?}");
    println!("{:.2} {:.2}", circle::area(1.0), shapes::circle_area(2.0));
    println!("{:?} {:?} {:?}", check(), read(), 3.cmp(&5) == Ordering::Less);
    println!("an i64 is {} bytes", mem::size_of::<i64>());
}
