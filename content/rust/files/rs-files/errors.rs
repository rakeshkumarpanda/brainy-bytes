// 4.7 Files, folders and processes
// Example "errors" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fs;
use std::io::{self, ErrorKind};

fn load_settings(path: &str) -> io::Result<String> {
    match fs::read_to_string(path) {
        Ok(text) => Ok(text),
        Err(e) if e.kind() == ErrorKind::NotFound => {
            println!("{path} not found, writing the defaults");
            let defaults = "theme=light\nlang=hi\n".to_string();
            fs::write(path, &defaults)?;
            Ok(defaults)
        }
        Err(e) => Err(e),                         // anything else is a real problem
    }
}

fn main() {
    let first = load_settings("settings.ini").unwrap();
    let second = load_settings("settings.ini").unwrap();
    println!("same both times: {}", first == second);

    match fs::read_to_string("/no/such/folder/x.txt") {
        Ok(_) => println!("found it"),
        Err(e) => println!("kind: {:?}, message: {e}", e.kind()),
    }

    fs::create_dir_all("data").unwrap();
    let e = fs::read_to_string("data").unwrap_err();
    println!("reading a folder as text: {:?}", e.kind());
}
