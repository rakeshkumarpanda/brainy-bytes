// 6.8 Monolith to microservices and back
// Program "distance" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

// The same question three times: to a function, to a program on the same computer, and to one that is sometimes away.
use serde_json::{Value, json};
use std::hint::black_box;
use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{Shutdown, TcpListener, TcpStream};
use std::time::{Duration, Instant};
use std::{env, error::Error, sync::mpsc, thread};

fn price(item: &str) -> Option<u64> {
    match item {
        "book" => Some(20),
        "pen" => Some(2),
        _ => None,
    }
}

/// Reads the first line and the headers. It gives the first line and the length of the body that follows.
fn head(reader: &mut impl BufRead) -> io::Result<(String, usize)> {
    let (mut first, mut length) = (String::new(), 0);
    reader.read_line(&mut first)?;
    loop {
        let mut line = String::new();
        reader.read_line(&mut line)?;
        match line.trim_end().split_once(": ") {
            Some(("Content-Length", value)) => length = value.parse().unwrap_or(0),
            Some(_) => {}
            None => return Ok((first, length)),
        }
    }
}

/// Answers the questions of one connection until the client hangs up.
fn price_service(line: &TcpStream) -> io::Result<()> {
    let mut reader = BufReader::new(line);
    loop {
        let (first, _) = head(&mut reader)?;
        let Some(path) = first.split(' ').nth(1) else { return Ok(()) };
        let body = json!({"price": price(path.trim_matches('/'))}).to_string();
        let answer = format!("HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{body}", body.len());
        (&mut &*line).write_all(answer.as_bytes())?;
    }
}

struct Connection {
    reader: BufReader<TcpStream>,
}

impl Connection {
    fn open(port: u16) -> io::Result<Self> {
        let line = TcpStream::connect(("127.0.0.1", port))?;
        line.set_read_timeout(Some(Duration::from_secs(2)))?;
        line.set_nodelay(true)?;
        Ok(Connection { reader: BufReader::new(line) })
    }

    fn ask(&mut self, item: &str) -> io::Result<u64> {
        let question = format!("GET /{item} HTTP/1.1\r\nHost: prices\r\n\r\n");
        self.reader.get_mut().write_all(question.as_bytes())?;
        let (_, length) = head(&mut self.reader)?;
        let mut body = vec![0; length];
        self.reader.read_exact(&mut body)?;
        let answer: Value = serde_json::from_slice(&body)?;
        answer["price"].as_u64().ok_or(ErrorKind::InvalidData.into())
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let (accident, accidents) = mpsc::channel::<()>();
    let server = thread::spawn(move || -> io::Result<()> {
        let (line, _) = listener.accept()?;
        let worker = line.try_clone()?;
        thread::spawn(move || price_service(&worker));
        accidents.recv().ok(); // the server runs until this message arrives
        line.shutdown(Shutdown::Both)
    });

    const N: u32 = 2000;
    let (mut total, mut total_far) = (0, 0);
    let start = Instant::now();
    for _ in 0..N {
        total += price(black_box("book")).ok_or("no price")?; // black_box: the compiler must not leave the call out
    }
    let near = start.elapsed().as_secs_f64();

    let mut conn = Connection::open(port)?;
    conn.ask("book")?; // open the connection before the clock starts
    let start = Instant::now();
    for _ in 0..N {
        total_far += conn.ask("book")?;
    }
    let far = start.elapsed().as_secs_f64();

    println!("same answer: {}", total == total_far);
    println!("function call: {:8.3} microseconds", near / f64::from(N) * 1e6);
    println!("HTTP call:     {:8.0} microseconds, over a network add the travel time", far / f64::from(N) * 1e6);
    println!("factor: more than {}", 10_u64.pow((far / near).log10() as u32));

    accident.send(())?;
    server.join().map_err(|_| "the server broke")??; // the price service is gone
    println!("function: {}", price("pen").ok_or("no price")?);
    match Connection::open(port).and_then(|mut conn| conn.ask("pen")) {
        Ok(price) => println!("service: {price}"),
        Err(error) => println!("service: {:?}", error.kind()),
    }
    Ok(())
}
