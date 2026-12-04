// 5.1 Performance
// Example "iter" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn sum_of_even_squares_loop(v: &[u64]) -> u64 {
    let mut total = 0;
    for i in 0..v.len() {
        if v[i] % 2 == 0 {
            total += v[i] * v[i];
        }
    }
    total
}

fn sum_of_even_squares_iter(v: &[u64]) -> u64 {
    v.iter().filter(|&&x| x % 2 == 0).map(|&x| x * x).sum()
}

fn main() {
    let v: Vec<u64> = (1..=10).collect();
    println!("loop: {}", sum_of_even_squares_loop(&v));
    println!("iterator: {}", sum_of_even_squares_iter(&v));
    let words = ["fast", "safe", "fun"];
    let mut joined = String::with_capacity(32);      // one allocation for all the pieces
    for (i, w) in words.iter().enumerate() {
        if i > 0 {
            joined.push_str(", ");
        }
        joined.push_str(w);
    }
    println!("{joined} (capacity {})", joined.capacity());
}
