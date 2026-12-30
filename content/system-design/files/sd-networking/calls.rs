// 1.2 Networking that changes designs
// Program "calls" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 calls.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A checkout page makes six calls. Each needs some milliseconds and the results of other calls.
use std::collections::HashMap;

struct Call {
    name: &'static str,
    ms: u32,
    needs: &'static [&'static str], // the calls that must be ready first
}

fn main() {
    let calls = [
        Call { name: "user", ms: 20, needs: &[] },
        Call { name: "cart", ms: 30, needs: &["user"] },
        Call { name: "stock", ms: 40, needs: &["cart"] },
        Call { name: "prices", ms: 25, needs: &["cart"] },
        Call { name: "tax", ms: 15, needs: &["prices"] },
        Call { name: "recommend", ms: 60, needs: &["user"] },
    ];

    let mut done = HashMap::new();
    for call in &calls {
        let start = call.needs.iter().map(|need| done[need]).max().unwrap_or(0); // wait for the slowest thing it needs
        let ready = start + call.ms;
        done.insert(call.name, ready);
        println!("{:10} starts at {start:3} ms, ready at {ready:3} ms", call.name);
    }
    let in_a_row: u32 = calls.iter().map(|call| call.ms).sum();
    let last = done.values().max().unwrap_or(&0);
    println!("one after another {in_a_row} ms, as early as possible {last} ms");
}
