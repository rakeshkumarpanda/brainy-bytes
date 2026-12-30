// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "sequence" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 sequence.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

use std::collections::HashMap;

/// The leader of one partition. For each producer it remembers the number that must come next.
#[derive(Default)]
struct Partition {
    log: Vec<&'static str>,
    next: HashMap<&'static str, u32>,
}

impl Partition {
    fn append(&mut self, producer: &'static str, number: u32, value: &'static str) -> String {
        let next = self.next.entry(producer).or_insert(0);
        if number < *next {
            return "known, not written again".to_string();
        }
        if number > *next {
            return format!("refused, number {next} is missing");
        }
        self.log.push(value);
        *next += 1;
        format!("written at {}", self.log.len() - 1)
    }
}

fn main() {
    let mut p = Partition::default();
    println!("m0:          {}", p.append("P7", 0, "m0"));
    println!("m1:          {} (the answer gets lost)", p.append("P7", 1, "m1"));
    println!("m1 again:    {}", p.append("P7", 1, "m1"));
    println!("m3 too soon: {}", p.append("P7", 3, "m3"));
    println!("m2:          {}", p.append("P7", 2, "m2"));
    println!("m3 again:    {}", p.append("P7", 3, "m3"));
    println!("{:?}", p.log);

    // The program is started again. It gets a new producer id and sends m3 once more.
    println!("after a restart: {}", p.append("P8", 0, "m3"));
    println!("{:?}", p.log);
}
