//@note The standard library has no random numbers, so the struct Random is a small generator called SplitMix64.
//@varies The random numbers are others than those of Python, so the sales and the sums differ from the text. The seed is chosen so that again four sales lie at midnight and the last one left is at minute 14,400.
// The debug round. The report of single days does not fit the report of the month. The program is given, the fault is not.
type Sale = (u64, u64); // minute since the start of the month, cents

fn day_report(sales: &[Sale], day: u64) -> u64 {
    let (start, end) = (day * 1440, (day + 1) * 1440);
    sales.iter().filter(|(minute, _)| start <= *minute && *minute <= end).map(|(_, cents)| cents).sum()
}

fn month_report(sales: &[Sale]) -> u64 {
    sales.iter().map(|(_, cents)| cents).sum()
}

fn all_days(sales: &[Sale]) -> u64 {
    (0..30).map(|day| day_report(sales, day)).sum()
}

/// The complaint, written as a question with yes or no.
fn wrong(sales: &[Sale]) -> bool {
    all_days(sales) != month_report(sales)
}

struct Random(u64);

impl Random {
    /// A number from 0 up to end, without end.
    fn below(&mut self, end: u64) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        (z ^ (z >> 31)) % end
    }
}

fn main() {
    let mut random = Random(141);
    let sales: Vec<Sale> = (0..4000).map(|_| (random.below(30 * 1440), 100 + random.below(8900))).collect();
    println!("month: {}  sum of days: {}", month_report(&sales), all_days(&sales));

    let (mut small, mut looks) = (sales.as_slice(), 0);
    while small.len() > 1 {
        // cut in half while one half still shows the fault
        let (first, second) = small.split_at(small.len() / 2);
        small = if wrong(first) { first } else { second };
        looks += 1;
    }
    let (minute, cents) = small[0];
    let day = minute / 1440;
    println!("after {looks} cuts one sale is left: ({minute}, {cents})  minute {minute} = {day} x 1440 + {}", minute % 1440);
    println!("day {} counts {}  day {day} counts {}", day - 1, day_report(small, day - 1), day_report(small, day));
    println!("sales at midnight in all: {}", sales.iter().filter(|(minute, _)| minute % 1440 == 0).count());
}
