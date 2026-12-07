// 1.5 Collections: Vec, String and HashMap
// Example "string" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut s = String::from("foo");
    s.push_str("bar");                     // add a &str
    s.push('!');                           // add one char
    println!("{s}");

    let s1 = String::from("Hello, ");
    let s2 = String::from("world!");
    let s3 = s1 + &s2;                     // s1 is moved here, s2 is borrowed
    println!("{s3}");

    let tic = String::from("tic");
    let tac = String::from("tac");
    let toe = String::from("toe");
    let all = format!("{tic}-{tac}-{toe}");    // borrows, moves nothing
    println!("{all}");

    let hello = "Здравствуйте";
    println!("{} chars, {} bytes", hello.chars().count(), hello.len());
    for c in "नमस्ते".chars() {
        print!("[{c}]");
    }
    println!();
    println!("upper: {}, contains 'bar'? {}, replaced: {}", s.to_uppercase(), s.contains("bar"), s.replace("foo", "baz"));
}
