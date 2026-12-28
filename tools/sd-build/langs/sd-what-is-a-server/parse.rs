//@note The header names and values go into a HashMap, which does the work of the dictionary in the Python version. The method split_once cuts a text at the first place where a mark appears and gives None when the mark is missing, so the program has to say what happens then.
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
