// 2.1 Packages, crates and modules
// Example "vis" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

mod library {
    pub(crate) fn for_this_crate() -> &'static str {
        "visible anywhere in this crate"
    }

    pub mod shelf {
        pub(super) fn for_parent() -> &'static str {
            "visible in library only"
        }
        pub(in crate::library) fn also_parent() -> &'static str {
            "same, written as a path"
        }
    }

    pub fn tour() -> String {
        format!("{} | {}", shelf::for_parent(), shelf::also_parent())
    }
}

fn main() {
    println!("{}", library::for_this_crate());
    println!("{}", library::tour());
}
