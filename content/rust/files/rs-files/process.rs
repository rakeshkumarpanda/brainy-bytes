// 4.7 Files, folders and processes
// Example "process" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::io::Write;
use std::process::{Command, Stdio};

fn main() -> std::io::Result<()> {
    // Run a program and collect what it prints
    let out = Command::new("echo").args(["namaste", "duniya"]).output()?;
    println!("echo said: {:?}, success: {}", String::from_utf8_lossy(&out.stdout).trim(), out.status.success());

    // Exit codes: 0 means fine, anything else is an error code chosen by the program
    let status = Command::new("sh").args(["-c", "exit 3"]).status()?;
    println!("exit code: {:?}", status.code());

    // Feed input through a pipe and read the result
    let mut child = Command::new("sort").stdin(Stdio::piped()).stdout(Stdio::piped()).spawn()?;
    child.stdin.take().unwrap().write_all(b"mango\napple\nbanana\n")?;  // dropping stdin closes the pipe
    let sorted = child.wait_with_output()?;
    println!("sorted: {:?}", String::from_utf8_lossy(&sorted.stdout).lines().collect::<Vec<_>>());

    // Environment variables for the child only
    let env = Command::new("sh").args(["-c", "echo $CITY"]).env("CITY", "Pune").output()?;
    println!("child saw CITY={}", String::from_utf8_lossy(&env.stdout).trim());

    // A program that does not exist is an error from spawn, not a panic
    match Command::new("no-such-tool").output() {
        Ok(_) => println!("ran"),
        Err(e) => println!("could not start: {:?}", e.kind()),
    }
    Ok(())
}
