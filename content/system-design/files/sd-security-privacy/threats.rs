// 7.8 Security and privacy architecture
// Program "threats" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 threats.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// From a drawing to a list of questions: every part, every kind of threat that fits it, the most exposed parts first.
enum Kind {
    Person,
    Process,
    Store,
    Flow,
}

impl Kind {
    fn threats(&self) -> &'static [&'static str] {
        match self {
            Kind::Person => &["spoofing", "repudiation"],
            Kind::Process => &["spoofing", "tampering", "repudiation", "disclosure", "denial", "privilege"],
            Kind::Store => &["tampering", "repudiation", "disclosure", "denial"],
            Kind::Flow => &["tampering", "disclosure", "denial"],
        }
    }
}

fn main() {
    let parts = [
        ("customer", Kind::Person, 0, 2),
        ("customer to app", Kind::Flow, 1, 3),
        ("app", Kind::Process, 1, 3),
        ("app to database", Kind::Flow, 0, 3),
        ("database", Kind::Store, 0, 3),
        ("test copy of the data", Kind::Store, 1, 3),
    ];
    // name, kind, does it touch the outside world (0 or 1), how bad is a loss (1 to 3)

    let mut rows: Vec<_> =
        parts.iter().map(|(name, kind, outside, harm)| (harm * (1 + outside), *name, kind.threats())).collect();
    rows.sort_by(|a, b| b.cmp(a));
    println!("questions in all: {}", rows.iter().map(|(_, _, threats)| threats.len()).sum::<usize>());
    for (weight, name, threats) in rows {
        println!("{weight}  {name}: {}", threats.join(", "));
    }
}
