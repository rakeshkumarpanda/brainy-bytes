// 7.3 Changing code and settings safely
// Program "config" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 config.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One settings file, four ways to receive it. The program has room for 200 rules, as in a real case of 2025.
const ROOM: usize = 200;

/// The code that really uses the file. It gives up when the rules do not fit.
fn parse(text: &str) -> Result<Vec<String>, String> {
    let rules: Vec<String> = text.split_whitespace().map(String::from).collect();
    match rules.len() {
        0 => Err("no rules at all".to_string()),
        n if n > ROOM => Err(format!("{n} rules, room for {ROOM}")),
        _ => Ok(rules),
    }
}

/// A second description of the same file, written by another team.
fn other_check(text: &str) -> bool {
    text.split_whitespace().count() <= 1000
}

/// The gate runs the very code that will read the file.
fn real_check(text: &str) -> bool {
    parse(text).is_ok()
}

struct Server {
    keep_last: bool,
    rules: Vec<String>,
    alive: bool,
    alarm: Option<String>,
}

impl Server {
    fn receive(&mut self, text: &str) {
        match parse(text) {
            Ok(rules) => self.rules = rules,
            Err(reason) => {
                self.alarm = Some(reason);
                self.alive = self.keep_last; // without a last good copy the program dies
            }
        }
    }
}

struct Way {
    name: &'static str,
    keep: bool,
    gate: Option<fn(&str) -> bool>,
    steps: &'static [usize],
}

impl Way {
    fn publish(&self, text: &str, fleet: &mut [Server]) -> String {
        if self.gate.is_some_and(|check| !check(text)) {
            return "refused at the gate".to_string();
        }
        let mut done = 0;
        for &size in self.steps {
            fleet[done..size].iter_mut().for_each(|server| server.receive(text));
            done = size;
            if fleet[..done].iter().any(|s| s.alarm.is_some()) {
                return format!("stopped after {done}");
            }
        }
        "sent to all".to_string()
    }
}

fn main() {
    let good = (0..120).map(|i| format!("r{i}")).collect::<Vec<_>>().join(" ");
    let double = format!("{good} {good}"); // each rule twice, because a query changed
    let ways = [
        Way { name: "no protection       ", keep: false, gate: None, steps: &[100] },
        Way { name: "other team's check  ", keep: false, gate: Some(other_check), steps: &[100] },
        Way { name: "keep the last good  ", keep: true, gate: None, steps: &[100] },
        Way { name: "steps of 1, 10, 100 ", keep: true, gate: None, steps: &[1, 10, 100] },
        Way { name: "check with real code", keep: true, gate: Some(real_check), steps: &[1, 10, 100] },
    ];
    for way in ways {
        let new_server = || Server { keep_last: way.keep, rules: vec!["r1".to_string()], alive: true, alarm: None };
        let mut fleet: Vec<Server> = (0..100).map(|_| new_server()).collect();
        way.publish(&good, &mut fleet);
        let what = way.publish(&double, &mut fleet);
        let alive = fleet.iter().filter(|s| s.alive).count();
        let alarms = fleet.iter().filter(|s| s.alarm.is_some()).count();
        println!("{}: {what:20} alive {alive:3}, saw the bad file {alarms:3}", way.name);
    }
}
