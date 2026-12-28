// Program "race" in Rust, from the Brainy Bytes System Design subject.

use std::sync::atomic::{AtomicI32, Ordering::SeqCst};
use std::sync::{Mutex, PoisonError};
use std::thread;
use std::time::Duration;

struct Lot {
    free: AtomicI32,
    lock: Option<Mutex<()>>,
}

impl Lot {
    fn new(free: i32, guarded: bool) -> Self {
        Lot { free: AtomicI32::new(free), lock: guarded.then(Mutex::default) }
    }

    fn enter(&self) -> bool {
        let _guard = self.lock.as_ref().map(|lock| lock.lock().unwrap_or_else(PoisonError::into_inner));
        self.look_then_take()
    }

    fn look_then_take(&self) -> bool {
        if self.free.load(SeqCst) <= 0 {
            return false;
        }
        thread::sleep(Duration::from_millis(50)); // printing the ticket. The others are not waiting
        self.free.fetch_sub(1, SeqCst);
        true
    }
}

fn rush(lot: &Lot, cars: usize) -> usize {
    thread::scope(|scope| {
        let threads: Vec<_> = (0..cars).map(|_| scope.spawn(|| lot.enter())).collect();
        threads.into_iter().filter_map(|t| t.join().ok()).filter(|yes| *yes).count()
    })
}

fn main() {
    for guarded in [false, true] {
        let label = if guarded { "with a lock:" } else { "without:" };
        println!("{label} {} of 8 cars got the last spot", rush(&Lot::new(1, guarded), 8));
    }
}
