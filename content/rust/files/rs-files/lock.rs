// 4.7 Files, folders and processes
// Example "lock" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fs::File;

fn main() -> std::io::Result<()> {
    // Only one copy of a nightly job may run at a time (File::lock, stable since Rust 1.89)
    let first = File::create("backup.lock")?;
    first.lock()?;                                   // waits until no one else holds the lock
    println!("first run holds the lock");

    let second = File::open("backup.lock")?;         // a second run of the program would do this
    match second.try_lock() {
        Ok(()) => println!("second run got the lock"),
        Err(e) => println!("second run must wait: {e}"),
    }

    first.unlock()?;
    println!("after unlock, second run: {:?}", second.try_lock().is_ok());
    Ok(())
}
