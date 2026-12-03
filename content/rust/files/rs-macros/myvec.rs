// 3.6 Macros: code that writes code
// Example "myvec" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

macro_rules! my_vec {
    ( $( $x:expr ),* $(,)? ) => {      // zero or more expressions, an optional trailing comma
        {
            let mut v = Vec::new();
            $(
                v.push($x);            // this line repeats once for every $x
            )*
            v
        }
    };
}

fn main() {
    let a: Vec<i32> = my_vec![];
    let b = my_vec![1, 2, 3];
    let c = my_vec!["red", "green",];
    println!("{a:?} {b:?} {c:?}");
}
