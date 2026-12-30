//@note HTTP is only text on a socket, so this program reads and writes it by hand. A real service in Rust uses the crate axum or hyper. The dates come from the crate chrono.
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
        //@ An @ and a number of seconds since 1970. This is how the standard wants it.
        headers += &format!("Deprecation: @{}\r\n", old_since.timestamp());
        //@ The older standard uses the usual date of HTTP.
        headers += &format!("Sunset: {}\r\n", gone_on.format(HTTP_DATE));
        //@ Where a person can read what to do.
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
        //@ A fixed day, so that the output is the same every time.
        let today = day(6)?; // we pretend, so that the output is always the same
        //@ The client calculates how much time its owner has.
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
