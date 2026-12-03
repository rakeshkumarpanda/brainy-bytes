// 1.4 Enums, Option and match
// Example "iflet" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn parse_age(text: &str) -> Option<u8> {
    text.trim().parse().ok()
}

fn greet(text: &str) -> String {
    let Some(age) = parse_age(text) else {
        return String::from("that is not an age");
    };
    format!("next year you will be {}", age + 1)
}

fn main() {
    let config_max = Some(3u8);
    if let Some(max) = config_max {
        println!("The maximum is configured to be {max}");
    }

    let maybe: Option<u8> = None;
    if let Some(v) = maybe {
        println!("got {v}");
    } else {
        println!("nothing there");
    }

    println!("{}", greet("12"));
    println!("{}", greet("twelve"));
    println!("is it Some? {}", matches!(config_max, Some(n) if n > 2));
}
