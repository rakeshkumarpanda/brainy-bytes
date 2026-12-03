// 4.1 Command line tools
// Example "files" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fs;
use std::io::{BufRead, BufReader};

fn main() -> std::io::Result<()> {
    fs::write("poem.txt", "Roses are red\nViolets are blue\nRust is fast\nAnd safe too\n")?;
    let text = fs::read_to_string("poem.txt")?;           // small files: read it all
    println!("{} bytes, {} lines", text.len(), text.lines().count());

    let file = fs::File::open("poem.txt")?;               // big files: one line at a time
    for (n, line) in BufReader::new(file).lines().enumerate() {
        let line = line?;
        if line.contains("are") {
            println!("line {}: {line}", n + 1);
        }
    }
    match fs::read_to_string("missing.txt") {
        Ok(_) => println!("found it"),
        Err(e) => println!("could not read missing.txt: {e}"),
    }
    Ok(())
}
