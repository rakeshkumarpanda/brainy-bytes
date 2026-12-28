//@note A trace id has 128 bits, and Rust has a number type of this size, u128.
//@varies The random numbers are others than those of Python, so the counts differ a little. The conclusions are the same, the head rule loses nearly all failures and the tail rule keeps every one.
// 200,000 made up requests. 0.1 percent fail and 0.5 percent are slow. Which ones do we still have tomorrow?
use rand::{RngExt, SeedableRng, rngs::StdRng};

#[derive(Clone, Copy, PartialEq)]
enum Kind {
    Failed,
    Slow,
    Normal,
}
use Kind::{Failed, Normal, Slow};

type Request = (Kind, u128);

//@ Everybody who sees this id comes to the same decision.
fn head((_, trace_id): &Request) -> bool {
    trace_id % 100 == 0 // 1 of 100, decided from the id alone
}

//@ It may look at the kind, because it waits for the end.
fn tail((kind, trace_id): &Request) -> bool {
    *kind != Normal || trace_id % 100 == 0 // everything strange, and 1 of 100 of the rest
}

fn count(requests: &[Request], kind: Kind) -> usize {
    requests.iter().filter(|(k, _)| *k == kind).count()
}

fn show(name: &str, requests: &[Request], rule: fn(&Request) -> bool) -> Vec<Request> {
    let kept: Vec<Request> = requests.iter().filter(|r| rule(r)).copied().collect();
    let [failed, slow, normal] = [Failed, Slow, Normal].map(|k| format!("{}/{}", count(&kept, k), count(requests, k)));
    let n = kept.len();
    let share = 100.0 * n as f64 / requests.len() as f64;
    println!("{name}  {:2},{:03}  {failed:>9}  {slow:>9}  {normal:>12}   {share:.1}%", n / 1000, n % 1000);
    kept
}

fn main() {
    let mut rng = StdRng::seed_from_u64(7);
    let mut requests: Vec<Request> = Vec::new();
    for _ in 0..200_000 {
        let kind = match rng.random::<f64>() {
            luck if luck < 0.001 => Failed,
            luck if luck < 0.006 => Slow,
            _ => Normal,
        };
        //@ The trace id, known from the beginning. The kind of the request is only known at its end.
        requests.push((kind, rng.random())); // the kind is known only at the end, the id at the start
    }

    println!("rule   kept   of failed   of slow   of normal   share of all");
    show("head", &requests, head);
    let kept = show("tail", &requests, tail);

    let bad = count(&kept, Failed);
    println!("counted naively, {:.1}% of the kept traces failed", 100.0 * bad as f64 / kept.len() as f64);
    //@ Each normal trace that we kept stands for 100 of its kind.
    let share = bad as f64 / (bad + count(&kept, Slow) + 100 * count(&kept, Normal)) as f64;
    println!("each normal one stands for 100, so the estimate is {:.2}%", 100.0 * share);
}
