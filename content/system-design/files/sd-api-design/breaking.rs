// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "breaking" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 breaking.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A tiny guard for an API. It compares two versions of the contract and names every change that can break a client.
struct Field {
    name: &'static str,
    kind: &'static str,
    needed: bool, // counts only for the request
}

const fn field(name: &'static str, kind: &'static str, needed: bool) -> Field {
    Field { name, kind, needed }
}

struct Contract {
    request: &'static [Field],
    answer: &'static [Field],
}

const OLD: Contract = Contract {
    request: &[field("cups", "int", true), field("note", "text", false)],
    answer: &[field("id", "int", false), field("state", "text", false), field("verified", "bool", false)],
};
const NEW: Contract = Contract {
    request: &[
        field("cups", "int", true),
        field("note", "text", false),
        field("town", "text", true),
        field("gift", "bool", false),
    ],
    answer: &[field("id", "text", false), field("state", "text", false), field("status", "text", false)],
};

fn find<'a>(fields: &'a [Field], name: &str) -> Option<&'a Field> {
    fields.iter().find(|f| f.name == name)
}

/// Every change with the answer to one question: does it break a client?
fn compare(old: &Contract, new: &Contract) -> Vec<(bool, String)> {
    let mut found = Vec::new();
    for Field { name, needed, .. } in new.request {
        match find(old.request, name) {
            None if *needed => found.push((true, format!("request: new field {name}, required"))),
            None => found.push((false, format!("request: new field {name}, optional"))),
            Some(before) if *needed && !before.needed => found.push((true, format!("request: {name} became required"))),
            Some(_) => {}
        }
    }
    for Field { name, kind, .. } in old.answer {
        match find(new.answer, name) {
            None => found.push((true, format!("answer: {name} is gone"))),
            Some(now) if now.kind != *kind => found.push((true, format!("answer: {name} was {kind}, is {}", now.kind))),
            Some(_) => {}
        }
    }
    for Field { name, .. } in new.answer {
        if find(old.answer, name).is_none() {
            found.push((false, format!("answer: new field {name}")));
        }
    }
    found
}

fn main() {
    let changes = compare(&OLD, &NEW);
    for (breaks, text) in &changes {
        println!("{} {text}", if *breaks { "BREAKS" } else { "ok    " });
    }
    println!("the build {}", if changes.iter().any(|(breaks, _)| *breaks) { "stops" } else { "goes on" });
}
