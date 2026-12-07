// 2.8 Patterns in depth
// Example "destruct" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

struct Point {
    x: i32,
    y: i32,
}

enum Color {
    Rgb(i32, i32, i32),
    Hsv(i32, i32, i32),
}

enum Message {
    Quit,
    Move { x: i32, y: i32 },
    Write(String),
    ChangeColor(Color),
}

fn main() {
    let p = Point { x: 0, y: 7 };
    let Point { x: a, y: b } = p;                   // rename while destructuring
    let Point { x, y } = p;                         // shorthand
    println!("a={a} b={b} x={x} y={y}");

    match p {
        Point { x, y: 0 } => println!("On the x axis at {x}"),
        Point { x: 0, y } => println!("On the y axis at {y}"),
        Point { x, y } => println!("On neither axis: ({x}, {y})"),
    }

    let msgs = [
        Message::ChangeColor(Color::Hsv(0, 160, 255)),
        Message::ChangeColor(Color::Rgb(255, 0, 0)),
        Message::Move { x: 1, y: 2 },
        Message::Write(String::from("hi")),
        Message::Quit,
    ];
    for msg in &msgs {
        match msg {
            Message::ChangeColor(Color::Rgb(r, g, b)) => println!("rgb {r} {g} {b}"),
            Message::ChangeColor(Color::Hsv(h, s, v)) => println!("hsv {h} {s} {v}"),
            Message::Move { x, y } => println!("move {x},{y}"),
            Message::Write(t) => println!("text {t}"),
            Message::Quit => println!("quit"),
        }
    }
    let ((feet, inches), Point { x, y }) = ((3, 10), Point { x: 3, y: -10 });
    println!("{feet}ft {inches}in at ({x}, {y})");
}
