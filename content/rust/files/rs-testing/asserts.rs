// 2.7 Testing with cargo test
// Example "asserts" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn add_two(a: i64) -> i64 {
    a + 2
}

fn greeting(name: &str) -> String {
    format!("Hello {name}!")
}

fn main() {
    assert!(add_two(1) > 0);                         // a bool must be true
    assert_eq!(add_two(2), 4);                       // left == right
    assert_ne!(add_two(2), 5);                       // left != right
    let result = greeting("Carol");
    assert!(result.contains("Carol"), "Greeting did not contain name, value was `{result}`");
    println!("all checks passed");
    assert_eq!(add_two(2), 5, "the sum is off");     // this one fails
}
