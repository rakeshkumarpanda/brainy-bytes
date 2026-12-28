// 6.8 Monolith to microservices and back
// Program "translate" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 translate.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two contexts use the same word, and an old system has words of its own. One place translates.
#[derive(Debug)]
#[allow(dead_code)] // the fields are only printed
struct Recipient {
    // what the shipping context calls a customer
    name: String,
    street: String,
    needs_ramp: bool,
}

#[derive(Debug)]
#[allow(dead_code)]
struct Payer {
    // what the payment context calls a customer
    account: String,
    trusted: bool,
}

#[allow(non_snake_case)] // these are the words of the old system
struct OldRow {
    // one row of the old system, exactly as it arrives
    NM1: &'static str,
    NM2: &'static str,
    STR: &'static str,
    FLG: &'static str,
    KTO: &'static str,
    MAHN: u32,
}

const OLD: [(&str, OldRow); 2] = [
    ("K1", OldRow { NM1: "RAO", NM2: "Priya", STR: "Hill Road 4", FLG: "RX", KTO: "77-1", MAHN: 0 }),
    ("K2", OldRow { NM1: "LEE", NM2: "Min", STR: "Lake View 9", FLG: "", KTO: "77-2", MAHN: 3 }),
];

/// The only place that knows the words of the old system.
struct OldCustomers;

impl OldCustomers {
    fn row(&self, key: &str) -> Option<&'static OldRow> {
        OLD.iter().find(|(k, _)| *k == key).map(|(_, row)| row)
    }

    fn recipient(&self, key: &str) -> Option<Recipient> {
        let r = self.row(key)?;
        let name = format!("{} {}{}", r.NM2, &r.NM1[..1], r.NM1[1..].to_lowercase());
        Some(Recipient { name, street: r.STR.to_string(), needs_ramp: r.FLG.contains('R') })
    }

    fn payer(&self, key: &str) -> Option<Payer> {
        let r = self.row(key)?;
        Some(Payer { account: r.KTO.to_string(), trusted: r.MAHN < 2 })
    }
}

fn main() {
    let door = OldCustomers;
    for (key, _) in OLD {
        if let (Some(recipient), Some(payer)) = (door.recipient(key), door.payer(key)) {
            println!("{recipient:?}");
            println!("   {payer:?}");
        }
    }
}
