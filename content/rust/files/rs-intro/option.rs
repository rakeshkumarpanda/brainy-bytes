// 1.1 What Rust is and why people love it
// Example "option" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn find_user(id: u32) -> Option<&'static str> {
    if id == 42 { Some("Ravi") } else { None }
}

fn main() {
    for id in [42, 7] {
        match find_user(id) {
            Some(name) => println!("user {id} is {name}"),
            None => println!("user {id} not found"),
        }
    }
}
