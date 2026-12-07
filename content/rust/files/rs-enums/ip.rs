// 1.4 Enums, Option and match
// Example "ip" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug)]
enum IpAddr {
    V4(u8, u8, u8, u8),
    V6(String),
}

#[derive(Debug)]
enum Message {
    Quit,                          // no data
    Move { x: i32, y: i32 },       // named fields, like a struct
    Write(String),                 // one String
    ChangeColor(i32, i32, i32),    // three numbers
}

impl Message {
    fn describe(&self) -> String {
        match self {
            Message::Quit => String::from("quit"),
            Message::Move { x, y } => format!("move to ({x}, {y})"),
            Message::Write(text) => format!("write '{text}'"),
            Message::ChangeColor(r, g, b) => format!("colour {r},{g},{b}"),
        }
    }
}

fn main() {
    let home = IpAddr::V4(127, 0, 0, 1);
    let loopback = IpAddr::V6(String::from("::1"));
    println!("{home:?} and {loopback:?}");

    let msgs = [Message::Quit, Message::Move { x: 3, y: 4 }, Message::Write(String::from("hi")), Message::ChangeColor(0, 160, 255)];
    for m in &msgs {
        println!("{}", m.describe());
    }
}
