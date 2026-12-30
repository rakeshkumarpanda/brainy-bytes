//== starter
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
    // your code here. split_once cuts a text at the first match
    Request::default()
}
//== solution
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
//== tests
parse_request("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n")
parse_request("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas")
parse_request("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").headers
