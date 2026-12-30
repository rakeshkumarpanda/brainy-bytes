//== starter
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
    // your code here
    vec![]
}

fn mode(old: &Schema, new: &Schema) -> &'static str {
    // your code here
    "NONE"
}
//== solution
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
//== tests
breaks(&schema([("id", "int", None)]), &schema([("id", "int", None), ("city", "string", None), ("age", "int", None)]))
breaks(&schema([("id", "int", None)]), &schema([("id", "string", None), ("city", "string", Some("null"))]))
mode(&schema([("id", "int", None)]), &schema([("id", "int", None), ("city", "string", Some("\"\""))]))
mode(&schema([("id", "int", None), ("mail", "string", None)]), &schema([("id", "int", None)]))
mode(&schema([("id", "int", None)]), &schema([("id", "int", None), ("mail", "string", None)]))
mode(&schema([("name", "string", None)]), &schema([("full_name", "string", None)]))
