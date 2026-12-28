//@note The answers are maps, as if they came from JSON, because a map can lose a field. The shop reads each field through the function field, and so the stand-in learns what was used. The enum Value names the two kinds that occur.
//@varies The words for the kinds are Text and Int here. The verdicts are the same.
// The shop writes down what it needs by testing itself against a stand-in. The price service then has to pass the list.
use Value::{Int, Text};
use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Copy)]
enum Value {
    Int(i64),
    Text(&'static str),
}

fn kind(value: Option<&Value>) -> &'static str {
    match value {
        Some(Int(_)) => "Int",
        Some(Text(_)) => "Text",
        None => "missing",
    }
}

type Answer = BTreeMap<&'static str, Value>;

trait Prices {
    fn field(&self, path: &str, name: &'static str) -> Option<Value>;
}

#[derive(Debug)]
struct Promise {
    path: &'static str,
    needs: BTreeMap<&'static str, &'static str>,
}

/// Answers like the price service and remembers what was asked and what was used.
struct StandIn {
    path: &'static str,
    answer: Answer,
    used: RefCell<BTreeSet<&'static str>>,
}

impl Prices for StandIn {
    fn field(&self, path: &str, name: &'static str) -> Option<Value> {
        assert_eq!(path, self.path);
        self.used.borrow_mut().insert(name);
        self.answer.get(name).copied()
    }
}

impl StandIn {
    fn write_down(self) -> Promise {
        let used = self.used.into_inner();
        let needs = used.into_iter().map(|name| (name, kind(self.answer.get(name)))).collect();
        Promise { path: self.path, needs }
    }
}

/// The code of the shop. It gives None if it cannot read the price.
fn label(prices: &impl Prices, item: u32) -> Option<String> {
    let path = format!("/price/{item}");
    let (Text(title), Int(cents)) = (prices.field(&path, "title")?, prices.field(&path, "cents")?) else {
        return None;
    };
    Some(format!("{title}: {:.2}", cents as f64 / 100.0))
}

/// Runs in the build of the price service.
fn verify(contract: &[Promise], service: impl Fn(&str) -> Answer) -> Vec<String> {
    let mut problems = Vec::new();
    for c in contract {
        let answer = service(c.path);
        for (name, wanted) in &c.needs {
            let got = kind(answer.get(name));
            if got != *wanted {
                problems.push(format!("{name} should be {wanted}, is {got}"));
            }
        }
    }
    problems
}

fn main() {
    let today = Answer::from([("title", Text("Atlas")), ("cents", Int(1250)), ("currency", Text("EUR"))]);
    let prices = StandIn { path: "/price/7", answer: today.clone(), used: RefCell::default() };
    println!("test of the shop: {}", label(&prices, 7).unwrap_or("no label".to_string()));
    let contract = [prices.write_down()];
    println!("contract: {contract:?}");

    let versions = [
        ("today", today),
        ("new field weight, currency dropped", [("title", Text("Atlas")), ("cents", Int(1250)), ("weight", Int(800))].into()),
        ("cents became text", [("title", Text("Atlas")), ("cents", Text("1250")), ("currency", Text("EUR"))].into()),
        ("cents renamed to amount", [("title", Text("Atlas")), ("amount", Int(1250)), ("currency", Text("EUR"))].into()),
    ];
    for (name, answer) in versions {
        let problems = verify(&contract, |_| answer.clone());
        let verdict = if problems.is_empty() { "all fine".to_string() } else { format!("{problems:?}") };
        println!("{name:36} {verdict}");
    }
}
