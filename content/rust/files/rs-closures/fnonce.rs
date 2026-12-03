// 2.5 Closures: functions that capture
// Example "fnonce" from the lesson. It does NOT compile on purpose: read the error, then fix it.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut list = [String::from("a"), String::from("b")];
    let mut sort_operations = vec![];
    let value = String::from("closure called");

    list.sort_by_key(|r| {
        sort_operations.push(value);
        r.clone()
    });
}
