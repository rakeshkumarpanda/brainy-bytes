// 2.6 Iterators: lazy chains of work
// Example "custom" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

struct Fibonacci {
    a: u64,
    b: u64,
}

impl Iterator for Fibonacci {
    type Item = u64;
    fn next(&mut self) -> Option<u64> {
        let out = self.a;
        self.a = self.b;
        self.b += out;
        Some(out)                      // never ends: the caller must stop it
    }
}

fn main() {
    let fib = Fibonacci { a: 0, b: 1 };
    let first: Vec<u64> = fib.take(10).collect();
    println!("{first:?}");
    let even_sum: u64 = Fibonacci { a: 0, b: 1 }
        .take_while(|&x| x < 4_000_000)
        .filter(|x| x % 2 == 0)
        .sum();
    println!("even Fibonacci numbers below four million add up to {even_sum}");
    let mut p = [3, 3, 5].iter().peekable();
    while let Some(x) = p.next() {
        if p.peek() == Some(&x) {
            println!("{x} repeats next");
        }
    }
}
