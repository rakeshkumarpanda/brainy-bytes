// 6.5 Multi-tenancy: many customers on one system
// Program "fair" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 fair.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One worker, one big customer and two small ones. Who waits how long?
use std::collections::VecDeque;

type Job = (u32, &'static str); // second, tenant

fn run(jobs: &[Job], fair: bool) -> Vec<(&'static str, Vec<u32>)> {
    let mut sorted = jobs.to_vec();
    sorted.sort_by_key(|job| job.0);
    let mut todo = VecDeque::from(sorted);
    let mut waits: Vec<(&'static str, Vec<u32>)> = vec![];
    let mut lines: VecDeque<(&'static str, VecDeque<Job>)> = VecDeque::new(); // one waiting line for each tenant
    let mut now = 0;
    while !todo.is_empty() || !lines.is_empty() {
        while let Some(job) = todo.pop_front_if(|job| job.0 <= now) {
            let name = if fair { job.1 } else { "all" };
            match lines.iter_mut().find(|line| line.0 == name) {
                Some((_, line)) => line.push_back(job),
                None => lines.push_back((name, VecDeque::from([job]))),
            }
        }
        // the tenant whose turn it is
        if let Some((name, mut line)) = lines.pop_front() {
            if let Some((start, tenant)) = line.pop_front() {
                match waits.iter_mut().find(|entry| entry.0 == tenant) {
                    Some((_, seconds)) => seconds.push(now - start),
                    None => waits.push((tenant, vec![now - start])),
                }
            }
            if !line.is_empty() {
                lines.push_back((name, line)); // back to the end of the round
            }
        }
        now += 1; // each job takes one second
    }
    waits
}

fn main() {
    let mut jobs = vec![(0, "whale"); 12];
    jobs.extend([(1, "asha"), (1, "ben"), (2, "asha")]);
    for (name, fair) in [("one line for all", false), ("one line for each", true)] {
        println!("{name}");
        for (tenant, w) in run(&jobs, fair) {
            let average = w.iter().sum::<u32>() as f64 / w.len() as f64;
            println!("   {tenant:5} waits {w:?}, on average {average:.1} s");
        }
    }
}
