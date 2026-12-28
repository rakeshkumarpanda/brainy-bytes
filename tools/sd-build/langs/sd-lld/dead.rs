//@note In Rust the lock holds the number, so nobody can touch the cents without the lock. The compiler stops data races in this way, but it does not see a deadlock. The Mutex of the standard library has no time limit, so a small loop with try_lock takes its place.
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
    //@ With the rule, both begin with the box whose name comes first.
    let turn = in_order && b.name < a.name;
    let (first, second) = if turn { (b, a) } else { (a, b) };
    let mut in_first = first.lock();
    //@ A short pause, so that the other one can take his first box.
    thread::sleep(Duration::from_millis(50)); // enough time for the other one to take his first box
    //@ A lock with a time limit. Without it the program would stand here for ever.
    let Some(mut in_second) = second.lock_within(Duration::from_millis(500)) else {
        return "gave up"; // the first lock is given back here
    };
    //@ Both numbers change while both locks are held.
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
