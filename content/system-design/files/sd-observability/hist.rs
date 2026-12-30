// 7.1 Observability: seeing inside a running system
// Program "hist" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 hist.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Three servers report how long their requests took. What is the p99 of all of them together?
use std::collections::BTreeMap;

/// The value that q percent of the requests do not exceed.
fn p(values: &[u32], q: f64) -> u32 {
    let mut sorted = values.to_vec();
    sorted.sort();
    sorted[(q / 100.0 * sorted.len() as f64).ceil() as usize - 1]
}

const BOUNDS: [u32; 5] = [25, 50, 100, 500, 1000]; // each server only counts how many requests were at most this slow

fn count(values: &[u32]) -> [u32; 5] {
    BOUNDS.map(|bound| values.iter().filter(|value| **value <= bound).count() as u32)
}

fn main() {
    let busy = [vec![20; 980], vec![900; 20]].concat(); // 1,000 requests, 2 percent are very slow
    let calm = [vec![15; 99], vec![40]].concat(); // 100 requests
    let idle = [vec![15; 99], vec![30]].concat(); // 100 requests
    let servers = [busy, calm, idle];

    let each = servers.each_ref().map(|server| p(server, 99.0));
    println!("p99 of each server : {each:?}");
    println!("average of the p99s: {}", each.iter().sum::<u32>() / 3);
    println!("p99 of all requests: {}", p(&servers.concat(), 99.0));

    let mut total = [0; 5];
    for server in &servers {
        for (sum, n) in total.iter_mut().zip(count(server)) {
            *sum += n;
        }
    }
    println!("buckets added up   : {:?}", BOUNDS.into_iter().zip(total).collect::<BTreeMap<_, _>>());

    let rank = 0.99 * f64::from(total[4]);
    let Some(i) = total.iter().position(|n| f64::from(*n) >= rank) else { return };
    let (low, high) = (f64::from(BOUNDS[i - 1]), f64::from(BOUNDS[i]));
    let (below, upto) = (f64::from(total[i - 1]), f64::from(total[i]));
    let guess = low + (high - low) * (rank - below) / (upto - below);
    println!("p99 from buckets   : between {low} and {high} ms, estimated {guess:.0}");
}
