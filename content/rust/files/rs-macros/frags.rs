// 3.6 Macros: code that writes code
// Example "frags" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

macro_rules! getter {
    ($name:ident, $t:ty, $value:expr) => {
        fn $name() -> $t {      // the macro writes a whole function for us
            $value
        }
    };
}

getter!(max_players, u8, 4);
getter!(game_title, &'static str, "Space Race");

macro_rules! show {
    ($e:expr) => {
        println!("{} = {:?}", stringify!($e), $e)   // stringify! turns code into text
    };
}

fn main() {
    show!(max_players());
    show!(game_title());
    show!(2 + 3 * 4);
}
