//@note The Rust standard library has no random numbers, and most programs take the crate rand. The struct Random is a small generator called SplitMix64, so this program needs no crate.
//@varies The random numbers are others than those of Python, so the counts differ a little and the conclusions are the same.
// The later timestamp wins. Two servers, and the clock of the second one is a little behind.
struct Register<T> {
    stamp: i64,
    value: Option<T>,
}

impl<T> Register<T> {
    fn new() -> Self {
        Register { stamp: -1, value: None }
    }

    fn write(&mut self, stamp: i64, value: T) -> bool {
        if stamp > self.stamp {
            self.stamp = stamp;
            self.value = Some(value);
            return true;
        }
        false // an older stamp: thrown away, and nobody is told
    }
}

struct Random(u64);

impl Random {
    /// A whole number below the limit.
    fn below(&mut self, limit: u64) -> i64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        ((z ^ (z >> 31)) % limit) as i64
    }
}

fn main() {
    let mut one = Register::new();
    println!("true time 1000, server A stamps 1000: {}", one.write(1000, "Main Street"));
    println!("true time 1050, server B stamps  950: {}", one.write(1050 - 100, "Station Road"));
    println!("the register says: {}", one.value.unwrap_or("nothing"));

    println!();
    println!("clock error   confirmed writes that vanished although they came later");
    for error in [0, 10, 50, 100, 500] {
        let mut random = Random(2);
        let (mut r, mut true_time, mut lost) = (Register::new(), 0, 0);
        for n in 0..10_000 {
            true_time += 1 + random.below(100); // about 50 ms between two writes of the same key
            let behind = if random.below(2) == 0 { error } else { 0 };
            if !r.write(true_time - behind, n) {
                lost += 1;
            }
        }
        println!("{error:8} ms   {lost:5} of 10000");
    }
}
