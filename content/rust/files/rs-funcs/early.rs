// 3.1 Functions, statements and expressions
// Example "early" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn ticket_price(age: u32) -> u32 {
    if age < 5 {
        return 0;                // leave early: small children are free
    }
    if age >= 60 {
        return 50;
    }
    100
}

fn main() {
    for age in [3, 30, 65] {
        println!("age {age}: {} rupees", ticket_price(age));
    }
}
