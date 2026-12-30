// 4.3 Consistency: what readers may expect
// Program "session" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 session.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two copies that lag. A small token in the hand of the user turns "some day" into a promise.
use Step::{Read, Write};

struct Replica {
    name: &'static str,
    lag: u32,
}

impl Replica {
    /// How many of the writes have reached this copy?
    fn version(&self, log: &[u32], now: u32) -> usize {
        log.iter().filter(|&&written| written + self.lag <= now).count()
    }
}

enum Step<'a> {
    Write,
    Read(&'a Replica),
}

fn run(with_token: bool) -> String {
    let (fast, slow) = (Replica { name: "fast", lag: 10 }, Replica { name: "slow", lag: 80 });
    let mut log = vec![]; // the times of all writes
    let mut token = 0;
    let mut out = vec![];
    let steps = [(0, Write), (20, Read(&fast)), (30, Read(&slow)), (50, Write), (70, Read(&slow)), (150, Read(&slow))];
    for (start, step) in steps {
        match step {
            Write => {
                log.push(start);
                token = token.max(log.len()); // the number of this write
                out.push(format!("{start}: write {}", log.len()));
            }
            Read(copy) => {
                let mut now = start;
                while with_token && copy.version(&log, now) < token {
                    now += 1; // this copy is too old for me, wait
                }
                let v = copy.version(&log, now);
                token = token.max(v);
                let waited = if now > start { format!(" after {}", now - start) } else { String::new() };
                out.push(format!("{start}: {} says {v}{waited}", copy.name));
            }
        }
    }
    out.join("   ")
}

fn main() {
    println!("without: {}", run(false));
    println!("token:   {}", run(true));
}
