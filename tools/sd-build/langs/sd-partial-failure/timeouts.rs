//@note The standard library has no random numbers, and most programs take the crates rand and rand_distr. The struct Random is a small generator called SplitMix64, and its method bell makes a number on a bell curve out of two of its numbers.
//@varies The random numbers are others than those of Python, so the counts differ a little and the conclusions are the same.
// Which timeout is right? 10,000 answers of a healthy server, most of them quick, a few slow.
struct Random(u64);

impl Random {
    /// A number from 0 up to 1, all equally likely.
    fn next(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }

    /// A number on the bell curve around 0 with the spread 1.
    fn bell(&mut self) -> f64 {
        (-2.0 * (1.0 - self.next()).ln()).sqrt() * (std::f64::consts::TAU * self.next()).cos()
    }
}

fn main() {
    let mut random = Random(26);
    let mut answers = Vec::new();
    for _ in 0..10_000 {
        let mut ms = (3.0 + 0.4 * random.bell()).exp(); // around 20 ms
        if random.next() < 0.01 {
            ms += 100.0 + 800.0 * random.next(); // one in a hundred meets a queue or a pause
        }
        answers.push(ms);
    }
    answers.sort_by(f64::total_cmp);

    let percentile = |p: f64| answers[(answers.len() as f64 * p / 100.0) as usize - 1];

    println!(
        "half are done in {:.0} ms, 99 percent in {:.0} ms, 99.9 percent in {:.0} ms",
        percentile(50.0),
        percentile(99.0),
        percentile(99.9)
    );
    println!("timeout   healthy answers given up   wait for a dead server, 3 attempts");
    for timeout in [30.0, 60.0, 100.0, 300.0, 1000.0, 5000.0] {
        let given_up = answers.iter().filter(|a| **a > timeout).count();
        let share = 100.0 * given_up as f64 / answers.len() as f64;
        println!("{timeout:5} ms   {given_up:6} = {share:5.2}%            {:7.2} s", 3.0 * timeout / 1000.0);
    }
}
