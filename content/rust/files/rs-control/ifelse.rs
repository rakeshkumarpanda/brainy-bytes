// 3.2 Control flow: if, match and loops
// Example "ifelse" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let temperature = 31;
    if temperature > 35 {
        println!("Very hot. Stay inside.");
    } else if temperature > 25 {
        println!("Warm. Drink water.");
    } else {
        println!("Pleasant.");
    }
    let clothes = if temperature > 25 { "cotton" } else { "sweater" };
    println!("wear {clothes}");
}
