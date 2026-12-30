// 1.1 What happens when you open a link
// Program "parse" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 parse.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// What a server receives: plain text lines. This parser reads an HTTP/1.1 request the way a server does.
use std::collections::HashMap;

fn main() {
    let raw = "GET /menu?table=7 HTTP/1.1\r\n\
               Host: shop.example\r\n\
               Accept: text/html\r\n\
               Cookie: session=ab12\r\n\
               \r\n";

    let (head, body) = raw.split_once("\r\n\r\n").unwrap_or((raw, ""));
    let mut lines = head.split("\r\n");
    let mut first = lines.next().unwrap_or("").split(' ');
    let (Some(method), Some(target), Some(version)) = (first.next(), first.next(), first.next()) else {
        println!("this is not an HTTP request");
        return;
    };
    let (path, query) = target.split_once('?').unwrap_or((target, ""));
    let mut headers = HashMap::new();
    for line in lines {
        let (name, value) = line.split_once(':').unwrap_or((line, ""));
        headers.insert(name.trim().to_lowercase(), value.trim());
    }

    println!("method : {method}");
    println!("path   : {path}");
    println!("query  : {query}");
    println!("version: {version}");
    println!("host   : {}", headers["host"]);
    println!("cookie : {}", headers.get("cookie").unwrap_or(&"none"));
    println!("body   : {body:?}");
}
