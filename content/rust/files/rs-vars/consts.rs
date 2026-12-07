// 2.1 Variables, mutability and shadowing
// Example "consts" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

const SECONDS_IN_HOUR: u32 = 60 * 60;
const SPEED_LIMIT_KMH: u32 = 50;
static APP_NAME: &str = "Brainy Bytes";

fn main() {
    let hours = 3;
    println!("{APP_NAME}: {hours} hours is {} seconds", hours * SECONDS_IN_HOUR);
    let speed = 62;
    if speed > SPEED_LIMIT_KMH {
        println!("{speed} km/h is {} over the limit", speed - SPEED_LIMIT_KMH);
    }
}
