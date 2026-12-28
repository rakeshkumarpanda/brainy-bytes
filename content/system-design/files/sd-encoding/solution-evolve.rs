// 3.4 Encoding and schema evolution
// Assignment: Find the changes that break a reader. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-evolve.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::collections::BTreeMap;

/// The default is written as JSON. So Some("null") is a default, and None means that there is no default.
struct Field {
    kind: &'static str, // the type, because type is a word of the language
    default: Option<&'static str>,
}

type Schema = BTreeMap<&'static str, Field>; // sorted by the name

fn schema<const N: usize>(fields: [(&'static str, &'static str, Option<&'static str>); N]) -> Schema {
    fields.into_iter().map(|(name, kind, default)| (name, Field { kind, default })).collect()
}

fn breaks(writer: &Schema, reader: &Schema) -> Vec<&'static str> {
    let bad = reader.iter().filter(|(name, field)| match writer.get(*name) {
        Some(known) => known.kind != field.kind,
        None => field.default.is_none(),
    });
    bad.map(|(name, _)| *name).collect() // a BTreeMap gives the names in order
}

fn mode(old: &Schema, new: &Schema) -> &'static str {
    match (breaks(old, new).is_empty(), breaks(new, old).is_empty()) {
        (true, true) => "FULL",
        (true, false) => "BACKWARD",
        (false, true) => "FORWARD",
        (false, false) => "NONE",
    }
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", breaks(&schema([("id", "int", None)]), &schema([("id", "int", None), ("city", "string", None), ("age", "int", None)])))) {
        Ok(text) => report(r#"breaks(&schema([("id", "int", None)]), &schema([("id", "int", None), ("city", "string", None), ("age", "int", None)]))"#, &text, r#"["age", "city"]"#),
        Err(_) => report(r#"breaks(&schema([("id", "int", None)]), &schema([("id", "int", None), ("city", "string", None), ("age", "int", None)]))"#, "a panic", r#"["age", "city"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", breaks(&schema([("id", "int", None)]), &schema([("id", "string", None), ("city", "string", Some("null"))])))) {
        Ok(text) => report(r#"breaks(&schema([("id", "int", None)]), &schema([("id", "string", None), ("city", "string", Some("null"))]))"#, &text, r#"["id"]"#),
        Err(_) => report(r#"breaks(&schema([("id", "int", None)]), &schema([("id", "string", None), ("city", "string", Some("null"))]))"#, "a panic", r#"["id"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", mode(&schema([("id", "int", None)]), &schema([("id", "int", None), ("city", "string", Some("\"\""))])))) {
        Ok(text) => report(r#"mode(&schema([("id", "int", None)]), &schema([("id", "int", None), ("city", "string", Some("\"\""))]))"#, &text, r#""FULL""#),
        Err(_) => report(r#"mode(&schema([("id", "int", None)]), &schema([("id", "int", None), ("city", "string", Some("\"\""))]))"#, "a panic", r#""FULL""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", mode(&schema([("id", "int", None), ("mail", "string", None)]), &schema([("id", "int", None)])))) {
        Ok(text) => report(r#"mode(&schema([("id", "int", None), ("mail", "string", None)]), &schema([("id", "int", None)]))"#, &text, r#""BACKWARD""#),
        Err(_) => report(r#"mode(&schema([("id", "int", None), ("mail", "string", None)]), &schema([("id", "int", None)]))"#, "a panic", r#""BACKWARD""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", mode(&schema([("id", "int", None)]), &schema([("id", "int", None), ("mail", "string", None)])))) {
        Ok(text) => report(r#"mode(&schema([("id", "int", None)]), &schema([("id", "int", None), ("mail", "string", None)]))"#, &text, r#""FORWARD""#),
        Err(_) => report(r#"mode(&schema([("id", "int", None)]), &schema([("id", "int", None), ("mail", "string", None)]))"#, "a panic", r#""FORWARD""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", mode(&schema([("name", "string", None)]), &schema([("full_name", "string", None)])))) {
        Ok(text) => report(r#"mode(&schema([("name", "string", None)]), &schema([("full_name", "string", None)]))"#, &text, r#""NONE""#),
        Err(_) => report(r#"mode(&schema([("name", "string", None)]), &schema([("full_name", "string", None)]))"#, "a panic", r#""NONE""#),
    }
}
