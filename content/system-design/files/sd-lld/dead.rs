// 8.14 The low level design round
// Program "dead" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 dead.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two employees move money between two boxes in opposite directions. Each needs both boxes at the same time.
use std::sync::{Mutex, MutexGuard, PoisonError};
use std::thread;
use std::time::{Duration, Instant};

struct MoneyBox {
    name: &'static str,
    cents: Mutex<i32>,
}

impl MoneyBox {
    fn new(name: &'static str) -> Self {
        MoneyBox { name, cents: Mutex::new(1000) }
    }

    fn lock(&self) -> MutexGuard<'_, i32> {
        self.cents.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Gives None when the lock was not free in time.
    fn lock_within(&self, limit: Duration) -> Option<MutexGuard<'_, i32>> {
        let end = Instant::now() + limit;
        while Instant::now() < end {
            if let Ok(guard) = self.cents.try_lock() {
                return Some(guard);
            }
            thread::sleep(Duration::from_millis(1));
        }
        None
    }
}

fn travel(a: &MoneyBox, b: &MoneyBox, cents: i32, in_order: bool) -> &'static str {
    let turn = in_order && b.name < a.name;
    let (first, second) = if turn { (b, a) } else { (a, b) };
    let mut in_first = first.lock();
    thread::sleep(Duration::from_millis(50)); // enough time for the other one to take his first box
    let Some(mut in_second) = second.lock_within(Duration::from_millis(500)) else {
        return "gave up"; // the first lock is given back here
    };
    let change = if turn { cents } else { -cents };
    *in_first += change;
    *in_second -= change;
    "done"
}

fn main() {
    for in_order in [false, true] {
        let (north, south) = (MoneyBox::new("north"), MoneyBox::new("south"));
        let answers = thread::scope(|scope| {
            let jobs = [
                scope.spawn(|| travel(&north, &south, 300, in_order)),
                scope.spawn(|| travel(&south, &north, 100, in_order)),
            ];
            jobs.map(|job| job.join().unwrap_or("gave up"))
        });
        let what = if answers.contains(&"gave up") { "at least one gave up" } else { "both done" };
        if in_order {
            println!("always north first: {what} north {} south {}", north.lock(), south.lock());
        } else {
            println!("each his own order:  {what}");
        }
    }
}
