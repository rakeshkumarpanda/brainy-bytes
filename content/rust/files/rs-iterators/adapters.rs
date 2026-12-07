// 2.6 Iterators: lazy chains of work
// Example "adapters" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let names = ["Asha", "Ravi", "Meera"];
    let marks = [91, 78, 85];

    for (i, (n, m)) in names.iter().zip(marks.iter()).enumerate() {
        println!("{}. {n} scored {m}", i + 1);
    }
    let all: Vec<i32> = (1..=3).chain(7..=8).rev().collect();
    println!("chain + rev: {all:?}");
    let words = vec!["hello world", "rust is fun"];
    let flat: Vec<&str> = words.iter().flat_map(|s| s.split(' ')).collect();
    println!("flat_map: {flat:?}");
    println!("skip 2: {:?}", marks.iter().skip(2).collect::<Vec<_>>());
    println!("fold: {}", marks.iter().fold(0, |acc, m| acc + m));
    println!("any above 90? {} all pass? {}", marks.iter().any(|&m| m > 90), marks.iter().all(|&m| m >= 40));
    println!("find: {:?}, position: {:?}", marks.iter().find(|&&m| m < 80), marks.iter().position(|&m| m == 85));
    let best = names.iter().zip(marks).max_by_key(|&(_, m)| m).unwrap();
    println!("top: {best:?}");
    let (pass, fail): (Vec<i32>, Vec<i32>) = [35, 60, 20, 90].into_iter().partition(|&m| m >= 40);
    println!("pass {pass:?} fail {fail:?}");
    println!("windows: {:?}", [1, 4, 9, 16].windows(2).map(|w| w[1] - w[0]).collect::<Vec<_>>());
    println!("chunks: {:?}", [1, 2, 3, 4, 5].chunks(2).collect::<Vec<_>>());
}
