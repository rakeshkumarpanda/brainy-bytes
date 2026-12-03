// 1.2 Install Rust and your first Cargo project
// Example "guess" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::io;

fn main() {
    let secret = 37;              // a real game would pick a random number with the rand crate
    println!("Guess the number between 1 and 100!");
    let mut tries = 0;
    loop {
        let mut line = String::new();
        io::stdin().read_line(&mut line).expect("could not read a line");
        let guess: u32 = match line.trim().parse() {
            Ok(n) => n,
            Err(_) => { println!("please type a number"); continue; }
        };
        tries += 1;
        if guess < secret {
            println!("{guess} is too small");
        } else if guess > secret {
            println!("{guess} is too big");
        } else {
            println!("{guess} is right! You needed {tries} tries.");
            break;
        }
    }
}
