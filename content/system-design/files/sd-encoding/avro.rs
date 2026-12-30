// 3.4 Encoding and schema evolution
// Program "avro" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 avro.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A small Avro: no names and no tags in the data. The reader needs the schema of the writer.
#[derive(Clone, Copy)]
enum Kind {
    Int,
    Text,
}

#[derive(Clone)]
enum Value {
    Number(i64),
    Words(String),
}
use Value::{Number, Words};

#[derive(Clone, Copy)]
struct Field {
    name: &'static str,
    kind: Kind,
    default: Option<&'static str>,
}

type Message = Vec<(&'static str, Value)>;

const fn field(name: &'static str, kind: Kind) -> Field {
    Field { name, kind, default: None }
}

fn words(text: &str) -> Value {
    Words(text.to_string())
}

fn get<'a>(message: &'a Message, name: &str) -> Option<&'a Value> {
    message.iter().find(|(known, _)| *known == name).map(|(_, value)| value)
}

/// Zigzag, then seven bits at a time.
fn number(out: &mut Vec<u8>, n: i64) {
    let mut n = if n >= 0 { n << 1 } else { (-n << 1) - 1 };
    while n > 127 {
        out.push((n & 127 | 128) as u8);
        n >>= 7;
    }
    out.push(n as u8);
}

fn read_number(data: &[u8], at: &mut usize) -> i64 {
    let (mut n, mut shift) = (0, 0);
    loop {
        let byte = i64::from(data[*at]);
        n |= (byte & 127) << shift;
        *at += 1;
        shift += 7;
        if byte < 128 {
            return if n % 2 == 0 { n >> 1 } else { -((n + 1) >> 1) };
        }
    }
}

fn write(message: &Message, schema: &[Field]) -> Vec<u8> {
    let mut out = vec![];
    for field in schema {
        // the order of the schema is the order of the bytes
        match get(message, field.name) {
            Some(Number(n)) => number(&mut out, *n),
            Some(Words(text)) => {
                number(&mut out, text.len() as i64);
                out.extend(text.as_bytes());
            }
            None => {}
        }
    }
    out
}

fn read(data: &[u8], writer: &[Field], reader: &[Field]) -> Result<Message, String> {
    let (mut found, mut at) = (vec![], 0);
    for field in writer {
        // walk through the bytes with the writer's schema
        let n = read_number(data, &mut at);
        let value = match field.kind {
            Kind::Int => Number(n),
            Kind::Text => {
                let start = at;
                at += n as usize;
                Words(String::from_utf8_lossy(&data[start..at]).into_owned())
            }
        };
        found.push((field.name, value));
    }
    let mut result = vec![];
    for field in reader {
        // then answer in the shape that the reader expects
        let value = get(&found, field.name).cloned().or(field.default.map(words));
        result.push((field.name, value.ok_or(format!("no value and no default for {}", field.name))?));
    }
    Ok(result)
}

fn hex(data: &[u8]) -> String {
    data.iter().map(|byte| format!("{byte:02x}")).collect::<Vec<_>>().join(" ")
}

fn show(message: &Message) -> String {
    let parts = message.iter().map(|(name, value)| match value {
        Number(n) => format!("{name}: {n}"),
        Words(text) => format!("{name}: {text:?}"), // :? shows invisible characters
    });
    format!("{{{}}}", parts.collect::<Vec<_>>().join(", "))
}

fn main() -> Result<(), String> {
    let spec = [field("a", Kind::Int), field("b", Kind::Text)];
    println!("spec example: {}", hex(&write(&vec![("a", Number(27)), ("b", words("foo"))], &spec)));
    let (id, name) = (field("id", Kind::Int), field("name", Kind::Text));
    let v1 = [id, name];
    let v2 = [id, name, Field { name: "city", kind: Kind::Text, default: Some("unknown") }];
    let v3 = [name, id, field("age", Kind::Int)];
    let old = write(&vec![("id", Number(27)), ("name", words("Asha"))], &v1);
    let new = write(&vec![("id", Number(27)), ("name", words("Asha")), ("city", words("Pune"))], &v2);
    println!("old data, new reader: {}", show(&read(&old, &v1, &v2)?));
    println!("new data, old reader: {}", show(&read(&new, &v2, &v1)?));
    if let Err(reason) = read(&old, &v1, &v3) {
        println!("a new field without a default: {reason}");
    }
    let swapped = [name, id];
    let small = write(&vec![("id", Number(2)), ("name", words("Asha"))], &v1);
    println!("read with the wrong schema: {}", show(&read(&small, &swapped, &v1)?));
    Ok(())
}
