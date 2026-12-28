//@note The checked files are the same small Python files, and the program looks at the first word of each line to find the imports. In Rust the compiler does a part of this work: what is not marked with pub stays private, and crates that need each other in a circle are an error.
// A guard for a modular monolith. It reads the imports and compares them with what the teams have agreed.
const MAY_USE: [(&str, &[&str]); 4] = [
    ("orders", &["catalogue"]),
    ("catalogue", &[]),
    ("payment", &["orders"]),
    ("reports", &["orders"]),
];

fn agreed(module: &str) -> Option<&'static [&'static str]> {
    MAY_USE.iter().find(|(name, _)| *name == module).map(|(_, uses)| *uses)
}

fn imports(source: &str) -> impl Iterator<Item = &str> {
    source.lines().filter_map(|line| {
        let mut words = line.split_whitespace();
        matches!(words.next(), Some("from" | "import")).then(|| words.next())?
    })
}

fn check(program: &[(&str, &str)]) -> Vec<String> {
    let mut found = Vec::new();
    for (path, source) in program {
        let me = path.split('/').next().unwrap_or_default();
        for target in imports(source) {
            let (other, inside) = target.split_once('.').unwrap_or((target, ""));
            if other == me || agreed(other).is_none() {
                continue; // own module, or a library
            }
            if inside != "api" {
                found.push(format!("{path}: {target} is private, use {other}.api"));
            }
            if !agreed(me).is_some_and(|uses| uses.contains(&other)) {
                found.push(format!("{path}: {me} may not use {other}"));
            }
        }
    }
    found
}

fn main() {
    let mut program = [
        ("orders/api.py", "from catalogue.api import price\nfrom orders.rules import check"),
        ("orders/rules.py", "import datetime"),
        ("catalogue/api.py", "from catalogue.tables import Book"),
        ("catalogue/tables.py", "import json"),
        ("payment/api.py", "from orders.api import total"),
        ("reports/monthly.py", "from payment.tables import Card\nfrom orders.api import total"),
    ];
    for line in check(&program) {
        println!("{line}");
    }
    program[1].1 = "from payment.api import paid"; // somebody is in a hurry
    println!("--- after the next commit");
    for line in check(&program) {
        println!("{line}");
    }
}
