// 7.2 SLOs, incidents and postmortems
// Program "where" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 where.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One minute of a shop, seen from two places. The app server crashed for a part of it.
#[derive(Clone, Copy, PartialEq)]
enum Answer {
    Ok,
    Slow,
    Error,
    Refused, // nobody was there to answer
}

fn is_up(r: &Answer) -> bool {
    !matches!(r, Answer::Error | Answer::Refused)
}

fn share(good: usize, total: usize) -> String {
    format!("{:.2} percent of {total}", 100.0 * good as f64 / total as f64)
}

fn main() {
    let mut requests = vec![Answer::Ok; 940];
    requests.extend([Answer::Slow; 20]);
    requests.extend([Answer::Error; 10]);
    requests.extend([Answer::Refused; 30]);

    // a dead program writes no log
    let seen_by_app: Vec<Answer> = requests.iter().copied().filter(|r| *r != Answer::Refused).collect();
    let seen_by_balancer = &requests; // it saw everybody who came to the door

    let up = |seen: &[Answer]| seen.iter().filter(|r| is_up(r)).count();
    println!("availability, app log      : {}", share(up(&seen_by_app), seen_by_app.len()));
    println!("availability, load balancer: {}", share(up(seen_by_balancer), seen_by_balancer.len()));
    let quick = requests.iter().filter(|r| **r == Answer::Ok).count();
    println!("good means answered AND quick: {}", share(quick, requests.len()));
}
