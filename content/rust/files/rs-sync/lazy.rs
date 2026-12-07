// 3.3 Shared state: Mutex, Arc and atomics
// Example "lazy" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::collections::HashMap;
use std::sync::{LazyLock, OnceLock};

static CODES: LazyLock<HashMap<&str, u16>> = LazyLock::new(|| {
    println!("(building the table once)");
    HashMap::from([("ok", 200), ("not found", 404), ("server error", 500)])
});

static APP_NAME: OnceLock<String> = OnceLock::new();

fn main() {
    println!("not found is {}", CODES["not found"]);
    println!("ok is {}", CODES["ok"]);
    APP_NAME.set(String::from("brainy")).unwrap();
    println!("second set fails: {}", APP_NAME.set(String::from("other")).is_err());
    println!("name: {}", APP_NAME.get().unwrap());
}
