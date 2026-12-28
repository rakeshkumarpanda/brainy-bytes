// 6.7 Resilience: when the neighbours are in trouble
// Program "shuffle" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 shuffle.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Shuffle sharding: how many hands are there, and how much do two hands share?
fn comb(n: u64, k: u64) -> u64 {
    (1..=k).fold(1, |hands, i| hands * (n - k + i) / i)
}

/// Chance that another random hand shares exactly k servers with mine.
fn overlap(servers: u64, hand: u64, k: u64) -> f64 {
    comb(hand, k) as f64 * comb(servers - hand, hand - k) as f64 / comb(servers, hand) as f64
}

fn grouped(n: u64) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", grouped(n / 1000), n % 1000) }
}

fn main() {
    for (servers, hand) in [(8, 2), (20, 4), (100, 5), (2048, 4)] {
        let hands = grouped(comb(servers, hand));
        let chances = [0, 1, 2].map(|k| format!("{:.2}%", 100.0 * overlap(servers, hand, k)));
        println!("{servers} servers, {hand} for each customer: {hands} hands");
        println!("   shares 0, 1, 2 ... with me: {}  all: 1 in {hands}", chances.join("  "));
    }
    let customers = 1000;
    println!("one bad customer among {customers} on 8 servers takes down with him");
    println!("   everybody on all servers: {}", customers - 1);
    println!("   four fixed pairs        : {:.0}", f64::from(customers - 1) / 4.0);
    println!("   hands of two            : about {:.0}", f64::from(customers - 1) / comb(8, 2) as f64);
}
