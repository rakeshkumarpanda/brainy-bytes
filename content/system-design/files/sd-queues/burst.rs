// 2.5 Queues and async work
// Program "burst" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 burst.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A sale begins. Jobs arrive faster than the workers can do them, and later slower.
fn main() {
    let arrivals = [40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40]; // jobs per minute, one number per minute
    let workers = 5;
    let per_worker = 20; // jobs one worker finishes in a minute
    let capacity = workers * per_worker;

    let mut waiting = 0;
    println!("minute  arrive  done  waiting  a new job waits");
    for (minute, new) in (1..).zip(arrivals) {
        waiting += new;
        let done = capacity.min(waiting);
        waiting -= done;
        println!("{minute:6}  {new:6}  {done:4}  {waiting:7}  {:9.1} min", waiting as f64 / capacity as f64);
    }
}
