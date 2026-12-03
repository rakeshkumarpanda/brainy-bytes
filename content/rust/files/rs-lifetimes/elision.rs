// 2.4 Lifetimes: how long references live
// Example "elision" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn first_word(s: &str) -> &str {                  // rule 1 + rule 2: output borrows from s
    s.split(' ').next().unwrap_or("")
}

struct Parser {
    text: String,
}

impl Parser {
    fn head(&self, _limit: &str) -> &str {         // rule 3: output borrows from self
        &self.text[..4]
    }
}

fn main() {
    println!("{}", first_word("hello world"));
    let p = Parser { text: String::from("rustacean") };
    println!("{}", p.head("ignored"));
}
