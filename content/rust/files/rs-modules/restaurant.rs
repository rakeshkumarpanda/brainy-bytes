// 2.1 Packages, crates and modules
// Example "restaurant" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

mod front_of_house {
    pub mod hosting {
        pub fn add_to_waitlist() -> &'static str {
            "added to the waitlist"
        }
        fn seat_at_table() {}          // private: only code inside hosting can call it
    }
}

mod back_of_house {
    pub fn fix_incorrect_order() -> String {
        cook_order();
        super::deliver_order()         // super: the parent module, here the crate root
    }
    fn cook_order() {}
}

fn deliver_order() -> String {
    String::from("order fixed and delivered")
}

pub fn eat_at_restaurant() {
    // absolute path
    println!("{}", crate::front_of_house::hosting::add_to_waitlist());
    // relative path
    println!("{}", front_of_house::hosting::add_to_waitlist());
    println!("{}", back_of_house::fix_incorrect_order());
}

fn main() {
    eat_at_restaurant();
}
