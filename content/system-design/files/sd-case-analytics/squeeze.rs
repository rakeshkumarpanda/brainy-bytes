// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "squeeze" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 squeeze.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Sixty measurements of one server, one for each second. We keep one line for the minute. What survives?
const EDGES: [u32; 8] = [10, 25, 50, 100, 250, 500, 1000, 2500];

fn avg(v: &[u32]) -> f64 {
    f64::from(v.iter().sum::<u32>()) / v.len() as f64
}

/// The place of the value that 99 of 100 do not exceed, counted from 1.
fn place99(count: usize) -> usize {
    (count as f64 * 0.99).ceil() as usize
}

fn p99(v: &[u32]) -> u32 {
    let mut sorted = v.to_vec();
    sorted.sort();
    sorted[place99(v.len()) - 1]
}

fn boxes(v: &[u32]) -> [usize; 8] {
    EDGES.map(|edge| v.iter().filter(|x| **x <= edge).count()) // how many are at most 10, at most 25, ...
}

fn main() {
    let times = [vec![20; 57], vec![900, 950, 980]].concat(); // milliseconds: three seconds of this minute were terrible
    println!("average: {:.1}  largest: {}", avg(&times), times.iter().max().unwrap_or(&0));

    // Two servers with different load. The average of the averages is wrong, and so is the average of percentiles.
    let busy = [vec![100; 900], vec![300; 100]].concat();
    let quiet = [vec![10; 9], vec![2000]].concat();
    let all = [&busy[..], &quiet[..]].concat();
    println!("average of two averages: {:.1}   true average: {:.1}", (avg(&busy) + avg(&quiet)) / 2.0, avg(&all));
    println!("average of two p99:      {:.1}   true p99: {}", f64::from(p99(&busy) + p99(&quiet)) / 2.0, p99(&all));

    // Counts in fixed boxes can be added, for any number of servers and minutes.
    let mut both = boxes(&busy);
    for (sum, n) in both.iter_mut().zip(boxes(&quiet)) {
        *sum += n;
    }
    let need = place99(both[7]);
    let edge = EDGES.iter().zip(both).find(|(_, n)| *n >= need).map_or(0, |(edge, _)| *edge);
    println!("p99 from added boxes: at most {edge} ms");
}
