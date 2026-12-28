// 6.8 Monolith to microservices and back
// Program "sunset" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add chrono in it.
// Save the file as src/main.rs and run it with cargo run.

// An old path of an API says goodbye in its headers, and a client that listens tells its owner.
use chrono::{DateTime, NaiveDateTime, TimeZone, Utc};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, error::Error, thread, time::Duration};

type Res<T> = Result<T, Box<dyn Error>>;

const HTTP_DATE: &str = "%a, %d %b %Y %H:%M:%S GMT";

fn day(month: u32) -> Res<DateTime<Utc>> {
    Utc.with_ymd_and_hms(2027, month, 1, 0, 0, 0).single().ok_or("no such day".into())
}

/// Reads one request and answers it. At the end the socket is dropped, which closes the line.
fn api(mut line: TcpStream) -> Res<()> {
    let (old_since, gone_on) = (day(1)?, day(7)?);
    let head: Vec<String> = BufReader::new(&line).lines().map_while(Result::ok).take_while(|l| !l.is_empty()).collect();
    let path = head.first().and_then(|first| first.split(' ').nth(1)).ok_or("no path")?;
    let mut headers = String::new();
    if path.starts_with("/v1/") {
        headers += &format!("Deprecation: @{}\r\n", old_since.timestamp());
        headers += &format!("Sunset: {}\r\n", gone_on.format(HTTP_DATE));
        headers += "Link: </docs/move-to-v2>; rel=\"deprecation\"\r\n";
    }
    write!(line, "HTTP/1.1 200 OK\r\n{headers}Content-Length: 0\r\nConnection: close\r\n\r\n")?;
    Ok(())
}

fn call(port: u16, path: &str) -> Res<()> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    line.set_read_timeout(Some(Duration::from_secs(5)))?;
    write!(line, "GET {path} HTTP/1.1\r\nHost: shop\r\nConnection: close\r\n\r\n")?;
    let mut answer = String::new();
    line.read_to_string(&mut answer)?;

    println!("{path} {}", answer.split(' ').nth(1).ok_or("no status")?);
    let header = |name: &str| answer.lines().find_map(|l| l.strip_prefix(name)?.strip_prefix(": "));
    for name in ["Deprecation", "Sunset", "Link"] {
        if let Some(value) = header(name) {
            println!("   {name}: {value}");
        }
    }
    if let Some(value) = header("Sunset") {
        let gone = NaiveDateTime::parse_from_str(value, HTTP_DATE)?.and_utc();
        let today = day(6)?; // we pretend, so that the output is always the same
        let left = gone - today;
        println!("   note to the owner: this path is gone in {} days", left.num_days());
    }
    Ok(())
}

fn main() -> Res<()> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            if let Err(error) = api(line) {
                eprintln!("a request failed: {error}");
            }
        }
    });
    call(port, "/v2/orders")?;
    call(port, "/v1/orders")
}
