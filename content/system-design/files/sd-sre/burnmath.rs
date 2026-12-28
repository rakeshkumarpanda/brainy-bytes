// 7.2 SLOs, incidents and postmortems
// Program "burnmath" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 burnmath.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Where 14.4 comes from, and how long each rule needs. All times are in hours.
const MONTH: f64 = 30.0 * 24.0;
const BUDGET: f64 = 0.001; // the goal is 99.9 percent

struct Rule {
    kind: &'static str,
    window: f64,
    share: f64, // how much of the budget may be used in this window
}

impl Rule {
    fn rate(&self) -> f64 {
        self.share * MONTH / self.window
    }
}

fn main() {
    let rules = [
        Rule { kind: "page", window: 1.0, share: 0.02 },
        Rule { kind: "page", window: 6.0, share: 0.05 },
        Rule { kind: "ticket", window: 72.0, share: 0.10 },
    ];
    for r in &rules {
        println!(
            "{:6} {:3.0}% of the budget in {:2} h: burn rate {:4.1}, error rate {:.2}%",
            r.kind, 100.0 * r.share, r.window, r.rate(), 100.0 * r.rate() * BUDGET
        );
    }

    println!("errors   burn   empty after   first alarm");
    for errors in [1.0, 0.1, 0.02, 0.01, 0.003, 0.0005] {
        let burn = errors / BUDGET;
        let empty = MONTH / burn;
        let first = rules
            .iter()
            .filter(|r| burn >= r.rate())
            .map(|r| (r.window * r.rate() / burn, r.kind))
            .min_by(|a, b| a.0.total_cmp(&b.0));
        let alarm = match first {
            Some((after, kind)) => format!("{kind} after {:6.1} min", after * 60.0),
            None => "never, and that is right".to_string(),
        };
        println!("{:5.2}%  {burn:5.1}   {empty:7.1} h    {alarm}", 100.0 * errors);
    }
}
