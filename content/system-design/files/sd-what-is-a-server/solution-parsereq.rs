// 1.1 What happens when you open a link
// Assignment: Read an HTTP request. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-parsereq.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
use std::fmt;

#[derive(Default)]
struct Request {
    method: String,
    path: String,
    query: String,
    headers: Vec<String>, // one text for each header, such as "host: s.example", because a HashMap has no order
    body: String,
}

// The tests compare this text. You do not have to change it.
impl fmt::Debug for Request {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let mut map = f.debug_map();
        map.entry(&"method", &self.method).entry(&"path", &self.path).entry(&"query", &self.query);
        map.entry(&"headers", &self.headers).entry(&"body", &self.body).finish()
    }
}

fn parse_request(raw: &str) -> Request {
    let (head, body) = raw.split_once("\r\n\r\n").unwrap_or((raw, ""));
    let mut lines = head.split("\r\n");
    let mut first = lines.next().unwrap_or("").split(' ');
    let method = first.next().unwrap_or("").to_string();
    let target = first.next().unwrap_or("");
    let (path, query) = target.split_once('?').unwrap_or((target, ""));
    let mut headers = Vec::new();
    for line in lines {
        let (name, value) = line.split_once(':').unwrap_or((line, ""));
        headers.push(format!("{}: {}", name.trim().to_lowercase(), value.trim()));
    }
    Request { method, path: path.to_string(), query: query.to_string(), headers, body: body.to_string() }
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
    match std::panic::catch_unwind(|| format!("{:?}", parse_request("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n"))) {
        Ok(text) => report(r#"parse_request("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n")"#, &text, r#"{"method": "GET", "path": "/a", "query": "x=1", "headers": ["host: s.example"], "body": ""}"#),
        Err(_) => report(r#"parse_request("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n")"#, "a panic", r#"{"method": "GET", "path": "/a", "query": "x=1", "headers": ["host: s.example"], "body": ""}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", parse_request("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas"))) {
        Ok(text) => report(r#"parse_request("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas")"#, &text, r#"{"method": "POST", "path": "/orders", "query": "", "headers": ["host: s", "content-type: text/plain"], "body": "two pizzas"}"#),
        Err(_) => report(r#"parse_request("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas")"#, "a panic", r#"{"method": "POST", "path": "/orders", "query": "", "headers": ["host: s", "content-type: text/plain"], "body": "two pizzas"}"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", parse_request("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").headers)) {
        Ok(text) => report(r#"parse_request("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").headers"#, &text, r#"["x-id: 7"]"#),
        Err(_) => report(r#"parse_request("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").headers"#, "a panic", r#"["x-id: 7"]"#),
    }
}
