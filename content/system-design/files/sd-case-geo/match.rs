// 8.5 Design nearby search and ride hailing
// Program "match" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 match.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Three riders, three drivers, and the minutes each driver would need. Greedy against the best plan.
const MINUTES: [(&str, [u32; 3]); 3] = [("Asha", [2, 3, 9]), ("Bela", [1, 8, 12]), ("Chen", [4, 5, 6])]; // to drivers 0, 1 and 2

/// Every way to give the free drivers to the riders from number rider on, as lists of minutes.
fn plans(rider: usize, free: &[usize]) -> Vec<Vec<u32>> {
    if rider == MINUTES.len() {
        return vec![vec![]];
    }
    let mut all = Vec::new();
    for &driver in free {
        let others: Vec<usize> = free.iter().copied().filter(|&d| d != driver).collect();
        for rest in plans(rider + 1, &others) {
            all.push([vec![MINUTES[rider].1[driver]], rest].concat());
        }
    }
    all
}

fn report(name: &str, waits: &[u32]) {
    let (sum, longest) = (waits.iter().sum::<u32>(), waits.iter().max().unwrap_or(&0));
    println!("{name:20} {waits:?} sum {sum} longest {longest}");
}

fn main() {
    let (mut free, mut greedy) = (vec![0, 1, 2], Vec::new());
    // each request is served at once
    for (_, minutes) in MINUTES {
        let Some(best) = free.iter().copied().min_by_key(|&driver| minutes[driver]) else { break };
        free.retain(|&driver| driver != best);
        greedy.push(minutes[best]);
    }
    report("one after the other:", &greedy);

    let plans = plans(0, &[0, 1, 2]);
    // look at all together
    if let Some(best) = plans.iter().min_by_key(|plan| plan.iter().sum::<u32>()) {
        report("all together:", best);
    }
    println!("plans compared: {}", plans.len());
}
