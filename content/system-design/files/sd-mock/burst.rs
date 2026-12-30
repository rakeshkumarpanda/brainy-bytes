// 8.16 Mock interviews and the final exam
// Program "burst" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 burst.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The last hour before the deadline, minute by minute. Uploads go to file storage, the check of each file waits in a line.
const CHECKED: u32 = 100 * 60 / 2; // 100 workers, 2 seconds for each file

/// Puts a comma before the last three digits.
fn show(n: u32) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", n / 1000, n % 1000) }
}

fn main() {
    let arrive = [vec![1_000; 50], vec![4_444; 9], vec![20_004]].concat(); // 110,000 of 200,000 students come in the last hour

    let (mut waiting, mut longest, mut minute) = (0, 0, 0);
    while minute < arrive.len() || waiting > 0 {
        waiting += arrive.get(minute).unwrap_or(&0);
        waiting -= CHECKED.min(waiting);
        longest = waiting.max(longest);
        minute += 1;
        if [50, 59, 60].contains(&minute) {
            println!("minute {minute}: {:>6} files wait for their check", show(waiting));
        }
    }
    let busiest = arrive.iter().copied().max().unwrap_or(0);
    println!("handed in: {}  busiest minute: {:.0} a second", show(arrive.iter().sum()), f64::from(busiest) / 60.0);
    println!("the last check is done {} minutes after the deadline", minute - arrive.len());
    println!("workers needed to check everything at once: {}", (busiest * 2).div_ceil(60));
}
