// 2.6 Rate limiting and load shedding
// Program "bucket" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 bucket.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A token bucket without a clock that ticks. The tokens are worked out when a request comes.
struct Bucket {
    size: f64,
    rate: f64,
    tokens: f64,
    last: f64,
}

impl Bucket {
    fn new(size: f64, per_second: f64) -> Self {
        Bucket { size, rate: per_second, tokens: size, last: 0.0 } // a new customer starts with a full bucket
    }

    fn allow(&mut self, now: f64) -> bool {
        let gained = (now - self.last) * self.rate;
        self.tokens = self.size.min(self.tokens + gained); // never more than the bucket can hold
        self.last = now;
        if self.tokens < 1.0 {
            return false;
        }
        self.tokens -= 1.0;
        true
    }
}

fn main() {
    let mut bucket = Bucket::new(4.0, 0.5);
    for now in [0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 2.0, 2.5, 4.0, 20.0, 20.0] {
        let answer = if bucket.allow(now) { "yes" } else { "no " };
        println!("second {now:4}: {answer}   {:.2} tokens left", bucket.tokens);
    }
}
