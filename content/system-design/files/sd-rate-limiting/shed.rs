// 2.6 Rate limiting and load shedding
// Program "shed" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 shed.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A server that can do 100 requests per second. Three kinds of requests, and the load grows.
const CAPACITY: u32 = 100;

type Kind = (&'static str, u32);

fn blind(load: &[Kind]) -> Vec<u32> {
    let total: u32 = load.iter().map(|(_, n)| n).sum();
    let share = (f64::from(CAPACITY) / f64::from(total)).min(1.0); // everybody loses the same part
    load.iter().map(|&(_, n)| (f64::from(n) * share).round() as u32).collect()
}

fn by_importance(load: &[Kind]) -> Vec<u32> {
    let mut left = CAPACITY;
    let mut served = Vec::new();
    for &(_, n) in load {
        // the list is sorted, the most important first
        let now = n.min(left);
        served.push(now);
        left -= now;
    }
    served
}

fn main() {
    let kinds: [Kind; 3] = [("pay", 20), ("browse", 50), ("report", 30)]; // requests per second on a normal day
    println!("load   wanted pay/browse/report   refuse blindly   refuse the least important");
    for times in [1.0, 1.5, 2.0, 4.0] {
        let load = kinds.map(|(name, n)| (name, (f64::from(n) * times).round() as u32));
        let wanted = format!("{:?}", load.map(|(_, n)| n));
        let blindly = format!("{:?}", blind(&load));
        println!("x{times:<4}  {wanted:26} {blindly:16} {:?}", by_importance(&load));
    }
}
