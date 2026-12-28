// 8.15 Staff level design
// Program "adr" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 adr.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Small check for a folder of decision records, to run on every change. The records are shortened to what the check needs.
use std::collections::HashMap;
use std::fmt;

#[derive(PartialEq)]
enum Status {
    Accepted,
    Superseded,
}

impl fmt::Display for Status {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str(if *self == Status::Accepted { "accepted" } else { "superseded" })
    }
}

struct Decision {
    no: usize,
    title: &'static str,
    status: Status,
    replaces: Option<usize>,
    bad_news: bool,
}

fn problems(records: &[Decision]) -> Vec<String> {
    let by_no: HashMap<usize, &Decision> = records.iter().map(|r| (r.no, r)).collect();
    let mut found = Vec::new();
    for want in 1..=records.len() {
        if !by_no.contains_key(&want) {
            found.push(format!("{want}: the number is missing. Was a record deleted?"));
        }
    }
    for r in records {
        if !r.bad_news {
            found.push(format!("{}: only good consequences are listed", r.no));
        }
        if let Some(old) = r.replaces.and_then(|no| by_no.get(&no)) {
            if old.status != Status::Superseded {
                found.push(format!("{} replaces {}, but {} still says {}", r.no, old.no, old.no, old.status));
            }
        }
    }
    found
}

fn main() {
    use Status::{Accepted, Superseded};
    let records = [
        Decision { no: 1, title: "Use PostgreSQL for orders", status: Accepted, replaces: None, bad_news: true },
        Decision { no: 2, title: "Send mails from the web server", status: Superseded, replaces: None, bad_news: true },
        Decision { no: 3, title: "Send mails through a queue", status: Accepted, replaces: Some(2), bad_news: true },
        Decision { no: 4, title: "Keep sessions in Redis", status: Accepted, replaces: None, bad_news: false },
        Decision { no: 6, title: "One repository for all services", status: Accepted, replaces: Some(1), bad_news: true },
    ];
    for line in problems(&records) {
        println!("{line}");
    }
    let valid: Vec<&str> = records.iter().filter(|r| r.status == Accepted).map(|r| r.title).collect();
    println!("{} decisions claim to be valid today", valid.len());
}
