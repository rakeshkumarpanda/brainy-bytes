//@note The standard library has no random numbers, so the struct Random is a small generator called SplitMix64. A rule is a closure that gets a minute and says true or false.
//@varies The random numbers are others than those of Python, so the sixty hiccups lie at other minutes. The seed is chosen so that the counts are the same as in the text.
// Thirty days of a shop, minute by minute, and four ways to raise an alarm. The goal is 99.9 percent.
const MINUTES: usize = 30 * 24 * 60;
const PER_MINUTE: f64 = 1000.0;
const BUDGET: f64 = 0.001;

struct Random(u64);

impl Random {
    /// A number from 0 up to end, without end.
    fn below(&mut self, end: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) % end as u64) as usize
    }
}

struct Trouble {
    name: &'static str,
    start: usize,
    length: usize,
    share: f64,
}

struct Alarm {
    start: usize,
    end: usize,
}

fn alarms(rule: &dyn Fn(usize) -> bool) -> Vec<Alarm> {
    let mut found: Vec<Alarm> = Vec::new();
    let mut on = false;
    for m in 0..MINUTES {
        let now = rule(m);
        if now && !on {
            found.push(Alarm { start: m, end: MINUTES });
        }
        if on && !now && let Some(last) = found.last_mut() {
            last.end = m;
        }
        on = now;
    }
    found
}

fn main() {
    let mut random = Random(3);
    let mut rate = vec![0.0002; MINUTES]; // the usual share of failures
    //@ Toast: short, harmless and frequent.
    for _ in 0..60 {
        rate[random.below(MINUTES)] = 0.03; // sixty short hiccups that heal by themselves
    }
    //@ Start, length in minutes and share of failures.
    let troubles = [
        Trouble { name: "outage", start: 10_000, length: 10, share: 1.0 },
        Trouble { name: "bad release", start: 20_000, length: 90, share: 0.02 },
        Trouble { name: "slow leak", start: 30_000, length: 4000, share: 0.0025 },
    ];
    for t in &troubles {
        rate[t.start..t.start + t.length].fill(t.share);
    }

    let mut total = vec![0.0];
    for (m, r) in rate.iter().enumerate() {
        total.push(total[m] + r * PER_MINUTE);
    }
    let spent = total[MINUTES] / (MINUTES as f64 * PER_MINUTE * BUDGET);
    println!("budget used in the month: {:.0}%", 100.0 * spent);

    // how many times too fast, over the last window
    //@ With a running total, each window is one subtraction.
    let burn = |minute: usize, window: usize| {
        let from = (minute + 1).saturating_sub(window);
        (total[minute + 1] - total[from]) / (window as f64 * PER_MINUTE) / BUDGET
    };
    // both windows must agree
    //@ The rule of the two people at the bathtub.
    let pair = |minute, long, short, limit| burn(minute, long) >= limit && burn(minute, short) >= limit;

    let rules: [(&str, &dyn Fn(usize) -> bool); 5] = [
        ("5 min over the goal", &|m| burn(m, 5) >= 1.0),
        ("36 h over the goal ", &|m| burn(m, 36 * 60) >= 1.0),
        ("1 h at 14.4        ", &|m| burn(m, 60) >= 14.4),
        //@ The first two rows of the table in the Workbook.
        ("two pairs that page", &|m| pair(m, 60, 5, 14.4) || pair(m, 360, 30, 6.0)),
        //@ The third row, which writes a ticket.
        ("3 day pair, ticket ", &|m| pair(m, 4320, 360, 1.0)),
    ];
    let names = troubles.iter().map(|t| format!("{:>17}", t.name)).collect::<Vec<_>>().join("   ");
    println!("rule                 alarms  false   {names}");
    for (name, rule) in rules {
        let alarms = alarms(rule);
        let belongs = |a: &Alarm, t: &Trouble, extra| t.start <= a.start && a.start < t.start + t.length + extra;
        let wrong = alarms.iter().filter(|a| !troubles.iter().any(|t| belongs(a, t, 60))).count();
        let cells: Vec<String> = troubles
            .iter()
            .map(|t| match alarms.iter().find(|a| belongs(a, t, 0)) {
                Some(a) => {
                    let quiet = a.end.saturating_sub(t.start + t.length);
                    format!("{:4} min, +{quiet:4}", a.start - t.start + 1)
                }
                None => format!("{:>17}", "missed"),
            })
            .collect();
        println!("{name}  {:5}  {wrong:5}   {}", alarms.len(), cells.join("   "));
    }
}
