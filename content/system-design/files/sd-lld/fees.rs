// 8.14 The low level design round
// Program "fees" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 fees.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The interviewer changes his mind three times. The lot is never opened, only the fee is put together anew.
trait Fee {
    fn cents(&self, minutes: u32) -> u32;
}

struct HourlyFee;
impl Fee for HourlyFee {
    fn cents(&self, minutes: u32) -> u32 {
        let m = minutes.max(1);
        let (days, hours) = (m / 1440, (m % 1440).div_ceil(60));
        let today = if hours == 0 { 0 } else { (300 + 200 * (hours - 1)).min(2000) };
        days * 2000 + today
    }
}

// "the first ten minutes should be free"
struct FreeStart<F> {
    inner: F,
    minutes: u32,
}
impl<F: Fee> Fee for FreeStart<F> {
    fn cents(&self, minutes: u32) -> u32 {
        if minutes <= self.minutes { 0 } else { self.inner.cents(minutes) }
    }
}

// "people who live here pay half"
struct Resident<F>(F);
impl<F: Fee> Fee for Resident<F> {
    fn cents(&self, minutes: u32) -> u32 {
        self.0.cents(minutes) / 2
    }
}

// "but on Sundays never more than 4.00"
struct AtMost<F> {
    inner: F,
    limit: u32,
}
impl<F: Fee> Fee for AtMost<F> {
    fn cents(&self, minutes: u32) -> u32 {
        self.limit.min(self.inner.cents(minutes))
    }
}

fn row(name: &str, numbers: [u32; 4]) {
    println!("{name:16} {}", numbers.map(|n| format!("{n:5}")).join(" "));
}

fn main() {
    let free_start = || FreeStart { inner: HourlyFee, minutes: 10 };
    let rules: [(&str, Box<dyn Fee>); 4] = [
        ("plain", Box::new(HourlyFee)),
        ("free start", Box::new(free_start())),
        ("resident", Box::new(Resident(free_start()))),
        ("resident Sunday", Box::new(AtMost { inner: Resident(free_start()), limit: 400 })),
    ];
    let stays = [8, 60, 61, 300];
    row("minutes", stays);
    for (name, fee) in &rules {
        row(name, stays.map(|m| fee.cents(m)));
    }
}
