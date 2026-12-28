//@note HTTP is only text on a socket, so this program reads and writes it by hand. A real server in Rust uses the crate axum or hyper. The page lies inside a Mutex, and the guard of the lock lives until the write is done, so comparing and writing are one step.
//@varies serde_json writes no spaces, so the page has 755 bytes in place of 758, and the tags begin with 253c and 452f in place of 42e9 and 45f3.
// Version tags over real HTTP: they save bytes when we read, and they save work when two people write.
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex, PoisonError};
use std::{env, error::Error, thread};

#[derive(Serialize, Deserialize)]
struct Page {
    title: String,
    text: String,
}

/// What a PUT may carry. A field that is missing is None.
#[derive(Deserialize)]
struct Change {
    title: Option<String>,
    text: Option<String>,
}

/// A fingerprint of the content, in quotes.
fn tag(page: &Page) -> serde_json::Result<String> {
    let hash = hex::encode(Sha256::digest(serde_json::to_string(page)?));
    //@ The tag is a fingerprint of the content. Equal content gives an equal tag.
    Ok(format!("\"{}\"", &hash[..10]))
}

fn header<'a>(head: &'a str, name: &str) -> Option<&'a str> {
    head.lines().filter_map(|line| line.split_once(": ")).find(|(key, _)| *key == name).map(|(_, value)| value)
}

/// Reads everything up to the empty line, and then the body.
fn read(line: &TcpStream) -> Result<(String, String), Box<dyn Error>> {
    let mut reader = BufReader::new(line);
    let mut head = String::new();
    while !head.ends_with("\r\n\r\n") {
        reader.read_line(&mut head)?;
    }
    let mut body = vec![0; header(&head, "Content-Length").unwrap_or("0").parse()?];
    reader.read_exact(&mut body)?;
    Ok((head, String::from_utf8(body)?))
}

/// The status, the tag and the body of the answer.
type Answer = (&'static str, Option<String>, String);

fn get(page: &Mutex<Page>, head: &str) -> Result<Answer, Box<dyn Error>> {
    let page = page.lock().unwrap_or_else(PoisonError::into_inner);
    let tag = tag(&page)?;
    // you have this version already
    if header(head, "If-None-Match") == Some(&tag) {
        //@ The client has this version, so no body is sent.
        return Ok(("304 Not Modified", Some(tag), String::new()));
    }
    Ok(("200 OK", Some(tag), serde_json::to_string(&*page)?))
}

fn put(page: &Mutex<Page>, head: &str, body: &str) -> Result<Answer, Box<dyn Error>> {
    let change: Change = serde_json::from_str(body)?;
    let Some(want) = header(head, "If-Match") else {
        //@ This API insists on a tag for every change.
        return Ok(("428 Precondition Required", None, String::new())); // say which version you have changed
    };
    //@ Comparing and writing must be one step, or two savers could both pass the check.
    let mut page = page.lock().unwrap_or_else(PoisonError::into_inner); // compare and write as one step
    let now = tag(&page)?;
    if want != now {
        //@ Somebody was faster. Nothing is changed.
        return Ok(("412 Precondition Failed", Some(now), String::new()));
    }
    if let Some(title) = change.title {
        page.title = title;
    }
    if let Some(text) = change.text {
        page.text = text;
    }
    Ok(("200 OK", Some(tag(&page)?), String::new()))
}

fn serve(mut line: TcpStream, page: &Mutex<Page>) -> Result<(), Box<dyn Error>> {
    let (head, body) = read(&line)?;
    let (status, tag, text) = if head.starts_with("PUT") { put(page, &head, &body)? } else { get(page, &head)? };
    let tag = tag.map_or(String::new(), |tag| format!("ETag: {tag}\r\n"));
    write!(line, "HTTP/1.1 {status}\r\n{tag}Content-Length: {}\r\nConnection: close\r\n\r\n{text}", text.len())?;
    Ok(())
}

fn call(port: u16, who: &str, method: &str, body: &str, condition: Option<(&str, &str)>) -> Result<(String, String), Box<dyn Error>> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    let extra = condition.map_or(String::new(), |(name, value)| format!("{name}: {value}\r\n"));
    write!(line, "{method} /pages/hours HTTP/1.1\r\nHost: wiki\r\n{extra}Content-Length: {}\r\n\r\n{body}", body.len())?;
    let mut answer = String::new();
    line.read_to_string(&mut answer)?;
    let (head, raw) = answer.split_once("\r\n\r\n").ok_or("no answer")?;
    let status = head.lines().next().unwrap_or("").trim_start_matches("HTTP/1.1 ");
    let note = condition.map_or(String::new(), |(name, value)| format!("{name} {value}"));
    let tag = header(head, "ETag");
    println!("{who:6} {method} {note:28} -> {status}, {} bytes, ETag {}", raw.len(), tag.unwrap_or("none"));
    Ok((tag.unwrap_or("").to_string(), raw.to_string()))
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let page = Arc::new(Mutex::new(Page { title: "Opening hours".into(), text: "Open from 9 to 5. ".repeat(40) }));
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let shared = page.clone();
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            let page = shared.clone();
            thread::spawn(move || serve(line, &page).inspect_err(|error| eprintln!("a request failed: {error}")).is_ok());
        }
    });
    let (old, _) = call(port, "phone", "GET", "", None)?;
    call(port, "phone", "GET", "", Some(("If-None-Match", &old)))?;
    println!();
    let (tag_a, _) = call(port, "Asha", "GET", "", None)?;
    let (tag_b, _) = call(port, "Ben", "GET", "", None)?;
    call(port, "Asha", "PUT", r#"{"text": "Open from 8 to 5."}"#, Some(("If-Match", &tag_a)))?;
    call(port, "Ben", "PUT", r#"{"title": "Hours"}"#, Some(("If-Match", &tag_b)))?;
    let (fresh, raw) = call(port, "Ben", "GET", "", None)?;
    println!("Ben now sees: {}", serde_json::from_str::<Page>(&raw)?.text);
    call(port, "Ben", "PUT", r#"{"title": "Hours"}"#, Some(("If-Match", &fresh)))?;
    call(port, "Carl", "PUT", r#"{"text": "Closed."}"#, None)?;
    println!("at the end: {}", serde_json::to_string(&*page.lock().unwrap_or_else(PoisonError::into_inner))?);
    Ok(())
}
