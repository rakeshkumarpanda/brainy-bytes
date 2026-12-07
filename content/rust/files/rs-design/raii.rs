// 5.2 Idiomatic design patterns
// Example "raii" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

struct Guard(&'static str);

impl Drop for Guard {
    fn drop(&mut self) {
        println!("  cleaning up {}", self.0);
    }
}

fn work(fail: bool) -> Result<(), String> {
    let _db = Guard("database connection");
    let _lock = Guard("file lock");
    if fail {
        return Err("something went wrong".into());   // both guards still clean up
    }
    println!("  work done");
    Ok(())
}

fn main() {
    println!("first call:");
    println!("{:?}", work(false));
    println!("second call:");
    println!("{:?}", work(true));
}
