// 3.4 Encoding and schema evolution
// Program "registry" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

// A small schema registry over HTTP: it gives every schema a number and refuses changes that break readers.
use serde_json::{Value, json};
use std::error::Error;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, thread};

type Result<T> = std::result::Result<T, Box<dyn Error + Send + Sync>>;

#[derive(Default)]
struct Registry {
    schemas: Vec<Value>, // all schemas
    history: Vec<usize>, // and the numbers in order
}

fn fields(schema: &Value) -> &[Value] {
    schema["fields"].as_array().map_or(&[], Vec::as_slice)
}

fn breaks(old: &Value, new: &Value) -> Vec<String> {
    let known = |name: &Value| fields(old).iter().any(|field| field["name"] == *name);
    let bad = fields(new).iter().filter(|field| !known(&field["name"]) && field.get("default").is_none());
    bad.filter_map(|field| field["name"].as_str()).map(String::from).collect()
}

impl Registry {
    fn register(&mut self, new: Value) -> (u16, Value) {
        if let Some(id) = self.schemas.iter().position(|schema| *schema == new) {
            return (200, json!({"id": id})); // known already: the same number again
        }
        let bad = self.history.last().map_or(vec![], |last| breaks(&self.schemas[*last], &new));
        if !bad.is_empty() {
            return (409, json!({"error": format!("not backward compatible: {} has no default", bad.join(", "))}));
        }
        self.schemas.push(new);
        self.history.push(self.schemas.len() - 1);
        (200, json!({"id": self.schemas.len() - 1}))
    }

    /// Reads one request from the connection and answers it.
    fn serve(&mut self, mut stream: TcpStream) -> Result<()> {
        let (first, body) = read_http(&stream)?;
        let path = first.split(' ').nth(1).unwrap_or("");
        let (status, answer) = if first.starts_with("POST") {
            self.register(serde_json::from_str(&body)?)
        } else {
            let id: usize = path.rsplit('/').next().unwrap_or("").parse()?;
            (200, self.schemas.get(id).cloned().unwrap_or_default())
        };
        let answer = answer.to_string();
        write!(stream, "HTTP/1.1 {status} -\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{answer}", answer.len())?;
        Ok(())
    }
}

/// The first line and the body of a request or of an answer.
fn read_http(stream: &TcpStream) -> Result<(String, String)> {
    let mut reader = BufReader::new(stream);
    let (mut first, mut length) = (String::new(), 0);
    reader.read_line(&mut first)?;
    loop {
        let mut line = String::new();
        reader.read_line(&mut line)?;
        if line.trim().is_empty() {
            break; // the headers end with an empty line
        }
        if let Some(value) = line.strip_prefix("Content-Length: ") {
            length = value.trim().parse()?;
        }
    }
    let mut body = vec![0; length];
    reader.read_exact(&mut body)?;
    Ok((first, String::from_utf8(body)?))
}

fn call(port: u16, method: &str, path: &str, body: &str) -> Result<(u16, Value)> {
    let mut stream = TcpStream::connect(("127.0.0.1", port))?;
    write!(stream, "{method} {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: {}\r\n\r\n{body}", body.len())?;
    let (first, answer) = read_http(&stream)?;
    let status = first.split(' ').nth(1).ok_or("an answer without a status")?;
    Ok((status.parse()?, serde_json::from_str(&answer)?))
}

fn main() -> Result<()> {
    let port: u16 = env::var("SD_HTTP_PORT").ok().and_then(|p| p.parse().ok()).unwrap_or(8601);
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        let mut registry = Registry::default();
        for stream in listener.incoming().flatten() {
            if let Err(error) = registry.serve(stream) {
                eprintln!("a request failed: {error}");
            }
        }
    });

    let (id, item) = (json!({"name": "id", "type": "int"}), json!({"name": "item", "type": "string"}));
    let v1 = json!({"name": "Order", "fields": [id, item]});
    let v2 = json!({"name": "Order", "fields": [id, item, {"name": "city", "type": "string"}]});
    let v3 = json!({"name": "Order", "fields": [id, item, {"name": "city", "type": "string", "default": "unknown"}]});
    for (name, schema) in [("version 1", &v1), ("city, no default", &v2), ("city, default", &v3)] {
        let (status, body) = call(port, "POST", "/schemas", &schema.to_string())?;
        println!("{name:17} {status} {body}");
    }

    // A message carries one marker byte, the number of its schema in 4 bytes, and then the data.
    let number = call(port, "POST", "/schemas", &v3.to_string())?.1["id"].as_u64().ok_or("no number")?;
    let message = [&[0], &u32::try_from(number)?.to_be_bytes()[..], b"\x36\x08rice\x08Pune"].concat();
    println!("message: {}", message.iter().map(|byte| format!("{byte:02x}")).collect::<Vec<_>>().join(" "));
    let found = u32::from_be_bytes(message[1..5].try_into()?);
    let (_, schema) = call(port, "GET", &format!("/schemas/{found}"), "")?;
    let names: Vec<_> = fields(&schema).iter().map(|field| &field["name"]).collect();
    println!("the reader asks for schema {found} -> {}", json!(names));
    Ok(())
}
