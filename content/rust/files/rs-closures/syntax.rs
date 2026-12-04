// 2.5 Closures: functions that capture
// Example "syntax" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn add_one_v1(x: u32) -> u32 { x + 1 }

fn main() {
    let add_one_v2 = |x: u32| -> u32 { x + 1 };
    let add_one_v3 = |x| { x + 1 };
    let add_one_v4 = |x| x + 1;
    println!("{} {} {} {}", add_one_v1(1), add_one_v2(2), add_one_v3(3u32), add_one_v4(4u32));

    let bonus = 10;
    let add_bonus = |score: i32| score + bonus;        // captures bonus from around it
    println!("{}", add_bonus(85));
}
