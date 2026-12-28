// 6.9 Testing distributed systems
// Program "faults" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

// A small saboteur between a shop and its stock service. It can delay, answer with an error, or cut in the middle.
use serde_json::Value;
use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Mutex, PoisonError};
use std::{env, error::Error, thread, time::Duration};

static MOOD: Mutex<&str> = Mutex::new("calm"); // what the saboteur does right now

fn mood() -> &'static str {
    *MOOD.lock().unwrap_or_else(PoisonError::into_inner)
}

fn stock(_path: &str, line: &mut TcpStream) -> io::Result<()> {
    line.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 11\r\n\r\n{\"left\": 3}")
}

fn saboteur(stock: u16, path: &str, line: &mut TcpStream) -> io::Result<()> {
    if mood() == "slow" {
        thread::sleep(Duration::from_secs(1));
    }
    if mood() == "error" {
        return line.write_all(b"HTTP/1.1 500 Internal Server Error\r\nContent-Length: 0\r\n\r\n");
    }
    let (_, body) = get(stock, path, Duration::from_secs(5))?;
    let sent = if mood() == "cut" { &body[..4] } else { &body };
    write!(line, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{sent}", body.len())
}

/// Every connection gets a thread. At its end the socket is dropped, which closes the line.
fn serve(port: u16, handler: impl Fn(&str, &mut TcpStream) -> io::Result<()> + Copy + Send + 'static) -> io::Result<()> {
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for mut line in listener.incoming().flatten() {
            thread::spawn(move || {
                let head: Vec<String> =
                    BufReader::new(&line).lines().map_while(Result::ok).take_while(|l| !l.is_empty()).collect();
                let path = head.first().and_then(|first| first.split(' ').nth(1)).unwrap_or("/");
                handler(path, &mut line).ok(); // the client may have left already
            });
        }
    });
    Ok(())
}

fn get(port: u16, path: &str, patience: Duration) -> io::Result<(u16, String)> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    line.set_read_timeout(Some(patience))?;
    write!(line, "GET {path} HTTP/1.1\r\nHost: stock\r\n\r\n")?;
    let mut reader = BufReader::new(line);
    let (mut head, mut length) = (String::new(), 0);
    while !head.ends_with("\r\n\r\n") {
        let before = head.len();
        if reader.read_line(&mut head)? == 0 {
            return Err(ErrorKind::UnexpectedEof.into());
        }
        if let Some(value) = head[before..].strip_prefix("Content-Length: ") {
            length = value.trim().parse().map_err(|_| ErrorKind::InvalidData)?;
        }
    }
    let status = head.split(' ').nth(1).and_then(|code| code.parse().ok()).ok_or(ErrorKind::InvalidData)?;
    let mut body = vec![0; length];
    reader.read_exact(&mut body)?; // an error if fewer bytes arrive than promised
    Ok((status, String::from_utf8_lossy(&body).into_owned()))
}

fn ask(port: u16) -> io::Result<(u16, String)> {
    get(port, "/stock/7", Duration::from_millis(300))
}

fn only_left(body: &str) -> Result<String, Box<dyn Error>> {
    let answer: Value = serde_json::from_str(body)?;
    let left = answer["left"].as_i64().ok_or("no number of pieces")?;
    Ok(format!("only {left} left"))
}

fn careless(port: u16) -> String {
    let page = ask(port).map_err(Into::into).and_then(|(_, body)| only_left(&body));
    page.unwrap_or("sold out".to_string()) // it will hardly ever happen
}

fn careful(port: u16) -> Result<String, Box<dyn Error>> {
    match ask(port) {
        Ok((200, body)) => only_left(&body),
        _ => Ok("available, ask us".to_string()),
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let base: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let (stock_port, between) = (base, base + 1);
    serve(stock_port, stock)?;
    serve(between, move |path, line| saboteur(stock_port, path, line))?;

    println!("mood     careless page       careful page");
    for mood in ["calm", "slow", "error", "cut", "calm"] {
        *MOOD.lock().unwrap_or_else(PoisonError::into_inner) = mood;
        println!("{mood:8} {:19} {}", careless(between), careful(between)?);
    }
    Ok(())
}
