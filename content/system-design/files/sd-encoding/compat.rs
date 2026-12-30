// 3.4 Encoding and schema evolution
// Program "compat" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 compat.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Which programs must be updated first? We try every pair of writer and reader.
struct Field {
    name: &'static str,
    kind: &'static str,
    has_default: bool,
}

fn field(name: &'static str, kind: &'static str) -> Field {
    Field { name, kind, has_default: false }
}

/// Says why the reader cannot use the data of the writer, or None if it can.
fn problem(writer: &[Field], reader: &[Field]) -> Option<String> {
    for wanted in reader {
        match writer.iter().find(|written| written.name == wanted.name) {
            None if !wanted.has_default => return Some(format!("{} is missing and has no default", wanted.name)),
            Some(written) if written.kind != wanted.kind => {
                return Some(format!("{} was {}, now {}", wanted.name, written.kind, wanted.kind));
            }
            _ => {}
        }
    }
    None
}

fn main() {
    let (id, email) = (|| field("id", "int"), || field("email", "string"));
    let v1 = [id(), email()];
    let changes = [
        ("add city with a default", vec![id(), email(), Field { name: "city", kind: "string", has_default: true }]),
        ("add city without a default", vec![id(), email(), field("city", "string")]),
        ("remove email", vec![id()]),
        ("rename email to mail", vec![id(), field("mail", "string")]),
        ("change id to a string", vec![field("id", "string"), email()]),
    ];
    for (change, v2) in changes {
        let backward = problem(&v1, &v2).is_none(); // new reader, old data
        let forward = problem(&v2, &v1).is_none(); // old reader, new data
        let (name, first) = match (backward, forward) {
            (true, true) => ("full", "any order"),
            (true, false) => ("backward", "readers first"),
            (false, true) => ("forward", "writers first"),
            (false, false) => ("none", "needs a plan"),
        };
        println!("{change:27} {name:9} {first}");
    }
}
