// 1.2 References, borrowing and slices
// Example "first" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn first_word(s: &str) -> &str {
    for (i, &byte) in s.as_bytes().iter().enumerate() {
        if byte == b' ' {
            return &s[0..i];
        }
    }
    &s[..]
}

fn main() {
    let my_string = String::from("hello world");
    let word = first_word(&my_string);      // a &String turns into &str by itself
    println!("first word: {word}");

    let literal = "good morning";           // a literal is already a &str
    println!("first word: {}", first_word(literal));

    let s = String::from("hello world");
    println!("{} | {} | {}", &s[0..5], &s[6..], &s[..]);
}
