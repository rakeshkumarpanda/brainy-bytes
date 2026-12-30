//@note A value is an enum: a number or a text. A real project lets the crate prost write a struct for every message.
//@varies The unknown bytes are printed as hexadecimal numbers here, and Python prints them as text. 22 is the tag of field 4, 04 is the length, and the last four bytes are the letters of Pune.
// The wire format of Protocol Buffers by hand: numbers and texts, each with a tag in front.
enum Value {
    Number(u64),
    Text(String),
}
use Value::{Number, Text};

type Message = Vec<(&'static str, Value)>;
type Schema = [(&'static str, u64)]; // name and field number

fn varint(out: &mut Vec<u8>, mut n: u64) {
    while n > 127 {
        out.push((n & 127 | 128) as u8); // seven bits, and the top bit says: more follows
        n >>= 7;
    }
    out.push(n as u8);
}

fn read_varint(data: &[u8], at: &mut usize) -> u64 {
    let (mut n, mut shift) = (0, 0);
    loop {
        let byte = u64::from(data[*at]);
        n |= (byte & 127) << shift;
        *at += 1;
        shift += 7;
        if byte < 128 {
            return n;
        }
    }
}

fn encode(message: &Message, schema: &Schema) -> Vec<u8> {
    let mut out = vec![];
    for (name, value) in message {
        let number = schema.iter().find(|(known, _)| known == name).map_or(0, |(_, number)| *number);
        match value {
            Number(n) => {
                varint(&mut out, number << 3 | 0);
                varint(&mut out, *n);
            }
            Text(text) => {
                varint(&mut out, number << 3 | 2);
                varint(&mut out, text.len() as u64);
                out.extend(text.as_bytes());
            }
        }
    }
    out
}

fn decode(data: &[u8], schema: &Schema) -> (Message, Vec<u8>) {
    let (mut message, mut unknown, mut at) = (vec![], vec![], 0);
    while at < data.len() {
        let start = at;
        let tag = read_varint(data, &mut at);
        let (number, kind) = (tag >> 3, tag & 7);
        let n = read_varint(data, &mut at);
        let mut value = Number(n);
        if kind == 2 {
            // the number was a length, the text follows
            let end = at + n as usize;
            value = Text(String::from_utf8_lossy(&data[at..end]).into_owned());
            at = end;
        }
        match schema.iter().find(|(_, known)| *known == number) {
            Some((name, _)) => message.push((*name, value)),
            None => unknown.extend(&data[start..at]), // not in my schema: keep the bytes as they are
        }
    }
    (message, unknown)
}

fn hex(data: &[u8]) -> String {
    data.iter().map(|byte| format!("{byte:02x}")).collect::<Vec<_>>().join(" ")
}

fn show(message: &Message) -> String {
    let parts = message.iter().map(|(name, value)| match value {
        Number(n) => format!("{name}: {n}"),
        Text(text) => format!("{name}: {text}"),
    });
    format!("{{{}}}", parts.collect::<Vec<_>>().join(", "))
}

fn main() {
    let mut number = vec![];
    varint(&mut number, 150);
    println!("150 as a varint: {}", hex(&number));
    let old = [("id", 1), ("name", 2)];
    let new = [("id", 1), ("full_name", 2), ("city", 4)]; // renamed field 2, new field 4
    let data = encode(&vec![("id", Number(150)), ("full_name", Text("Asha".into())), ("city", Text("Pune".into()))], &new);
    println!("{} bytes: {}", data.len(), hex(&data));
    let (message, unknown) = decode(&data, &old);
    println!("old program sees {} and keeps {}", show(&message), hex(&unknown));
    let again = [encode(&message, &old), unknown].concat();
    println!("passed on, the new program reads {}", show(&decode(&again, &new).0));
    let from_old = encode(&vec![("id", Number(7)), ("name", Text("Bilal".into()))], &old);
    println!("new program reads old data: {}", show(&decode(&from_old, &new).0));
    let wrong = [("id", 1), ("phone", 2)]; // somebody gives number 2 to another field
    println!("number 2 used again: {}", show(&decode(&data, &wrong).0));
}
