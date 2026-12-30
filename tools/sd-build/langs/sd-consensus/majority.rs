//@note The Rust standard library has no combinations like itertools in Python. Here a group is a number whose bits say who belongs to it, so two groups share a member when a & b is not 0.
// Why a majority? Two groups of more than half always share a member.
fn always_meet(size: u32) -> bool {
    //@ The numbers from 0 to 31 are all groups of A, B, C, D and E. Only those with the right number of members stay.
    let groups: Vec<u32> = (0..32_u32).filter(|g| g.count_ones() == size).collect();
    groups.iter().all(|a| groups.iter().all(|b| a & b != 0))
}

/// How many groups of k can be made out of n?
fn comb(n: i32, k: i32) -> i32 {
    (1..=k).fold(1, |count, i| count * (n - k + i) / i)
}

fn main() {
    for size in 1..=5 {
        println!("groups of {size} out of 5: any two share a member: {}", always_meet(size));
    }

    println!();
    let down: f64 = 0.01; // each machine is down 1 percent of the time
    println!("machines   majority   may fail   no majority available");
    for n in [1, 2, 3, 4, 5, 7] {
        let need = n / 2 + 1;
        //@ No majority is left when k machines are down and fewer than need are running.
        let bad: f64 = (n - need + 1..=n).map(|k| comb(n, k) as f64 * down.powi(k) * (1.0 - down).powi(n - k)).sum();
        println!("{n:8} {need:10} {:10}   {:9.6}%", n - need, bad * 100.0);
    }
}
