// 1.1 What happens when you open a link
// Program "pool" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 pool.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A web server with a fixed pool of workers. Each request needs one worker for some milliseconds.
// Requests that find every worker busy wait in the backlog.
fn main() {
    const WORKERS: usize = 2;
    let arrivals = [0, 0, 10, 20, 20, 30]; // ms when each request arrives
    let service = 50; // ms each request holds a worker

    let mut free_at = [0; WORKERS]; // when each worker is next free
    for (i, t) in arrivals.into_iter().enumerate() {
        let mut w = 0; // the worker who is free first
        for k in 1..WORKERS {
            if free_at[k] < free_at[w] {
                w = k;
            }
        }
        let start = free_at[w].max(t);
        free_at[w] = start + service;
        let wait = start - t;
        println!(
            "request {}: arrives {t:3} ms, worker {}, waits {wait:3} ms, done at {:3} ms",
            i + 1,
            w + 1,
            free_at[w]
        );
    }
    println!("last answer at {} ms", free_at.iter().max().unwrap_or(&0));
}
