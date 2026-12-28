// 4.3 Consistency: what readers may expect
// Program "checker" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 checker.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Is this history linearizable? Try every order that respects real time.
use Kind::{Read, Write};

#[derive(Clone, Copy, PartialEq)]
enum Kind {
    Read,
    Write,
}

#[derive(Clone, Copy)]
struct Op(&'static str, Kind, i32, u32, u32); // who, kind, value, start, end

/// Returns one good order of the operations, or None.
fn explain(todo: &[Op], value: i32, order: Vec<Op>) -> Option<Vec<Op>> {
    let Some(first_end) = todo.iter().map(|op| op.4).min() else {
        return Some(order); // nothing left to do
    };
    for (i, &op) in todo.iter().enumerate() {
        let Op(_, kind, v, start, _) = op;
        if start > first_end {
            continue; // another one was over before this one began
        }
        if kind == Read && v != value {
            continue; // a read must return the current value
        }
        let rest = [&todo[..i], &todo[i + 1..]].concat();
        let longer = [&order[..], &[op]].concat();
        if let Some(found) = explain(&rest, v, longer) {
            return Some(found);
        }
    }
    None
}

fn main() {
    let stories = [
        ("one", [Op("Asha", Write, 1, 0, 6), Op("Bilal", Read, 1, 2, 4), Op("Chen", Read, 1, 5, 8)]),
        ("two", [Op("Asha", Write, 1, 0, 6), Op("Bilal", Read, 0, 1, 5), Op("Chen", Read, 1, 2, 4)]),
        ("three", [Op("Asha", Write, 1, 0, 9), Op("Bilal", Read, 1, 2, 4), Op("Chen", Read, 0, 5, 8)]),
    ];
    for (name, history) in stories {
        let Some(order) = explain(&history, 0, vec![]) else {
            println!("{name}: NOT linearizable");
            continue;
        };
        let told: Vec<String> = order
            .iter()
            .map(|Op(who, kind, value, ..)| format!("{who} {} {value}", if *kind == Write { "writes" } else { "reads" }))
            .collect();
        println!("{name}: ok, {}", told.join(", "));
    }
}
