// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "sse" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 sse.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Server-sent events over one open HTTP answer. The line breaks once, and the client goes on where it stopped.
use std::collections::HashMap;
use std::io::{self, BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, error::Error, thread, time::Duration};

const STATES: [&str; 5] = ["paid", "packed", "on the way", "at the door", "delivered"];

fn events(mut line: TcpStream) -> io::Result<()> {
    let mut start = 0; // 0 for somebody new
    for header in BufReader::new(&line).lines() {
        let header = header?;
        if header.is_empty() {
            break;
        }
        if let Some(last) = header.strip_prefix("Last-Event-ID: ") {
            start = last.parse().unwrap_or(0);
        }
    }
    write!(line, "HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n")?;
    write!(line, "retry: 2000\n\n")?; // try again after 2 seconds
    for (number, state) in (1..).zip(STATES).skip(start) {
        thread::sleep(Duration::from_millis(50)); // in real life: wait until something happens
        write!(line, "id: {number}\ndata: order 12 is {state}\n\n")?; // an error means that the listener has gone
    }
    write!(line, ": nothing new, but the line is alive\n\n")
}

/// Reads events until the line ends, or until it has seen stop_after of them.
fn listen(port: u16, last: Option<String>, stop_after: Option<u32>) -> io::Result<Option<String>> {
    let mut socket = TcpStream::connect(("127.0.0.1", port))?;
    let from = last.as_ref().map_or(String::new(), |last| format!("Last-Event-ID: {last}\r\n"));
    write!(socket, "GET /orders/12/events HTTP/1.1\r\nHost: shop.example\r\nAccept: text/event-stream\r\n{from}\r\n")?;
    let mut last = last;
    let (mut event, mut got) = (HashMap::new(), 0);
    let lines = BufReader::new(socket).lines();
    for line in lines.skip_while(|line| line.as_ref().is_ok_and(|text| !text.is_empty())).skip(1) {
        let line = line?; // the headers are skipped
        if let Some(comment) = line.strip_prefix(':') {
            println!("   a comment: {}", comment.trim());
        } else if let Some((field, value)) = line.split_once(": ") {
            event.insert(field.to_string(), value.to_string());
        } else if let Some(data) = event.remove("data") {
            // an empty line ends the event
            last = event.remove("id");
            println!("   event {}: {data}", last.as_deref().unwrap_or("?"));
            got += 1;
            if Some(got) == stop_after {
                println!("   the tunnel begins, the line is dead");
                break;
            }
        }
    }
    Ok(last)
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            thread::spawn(move || events(line));
        }
    });
    println!("first connection");
    let last = listen(port, None, Some(2))?;
    println!("second connection, with Last-Event-ID: {}", last.as_deref().unwrap_or("none"));
    let last = listen(port, last, None)?;
    println!("last event seen: {}", last.as_deref().unwrap_or("none"));
    Ok(())
}
