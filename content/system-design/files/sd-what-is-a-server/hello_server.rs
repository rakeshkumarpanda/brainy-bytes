// 1.1 What happens when you open a link
// Program "hello_server" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 hello_server.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A real web server in about 40 lines: it listens on a port, reads requests and answers them.
use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, thread};

fn kitchen(mut stream: TcpStream) -> io::Result<()> {
    let mut lines = BufReader::new(stream.try_clone()?).lines();
    let first = lines.next().unwrap_or(Ok(String::new()))?;
    while lines.next().transpose()?.is_some_and(|line| !line.is_empty()) {}
    let mut words = first.split(' ');
    let (method, target) = (words.next().unwrap_or(""), words.next().unwrap_or(""));
    println!("server saw: {method} {target} from {}", stream.peer_addr()?.ip());
    let body = format!("Hello from the server. You asked for {target}\n");
    write!(
        stream,
        "HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
        body.len()
    )
}

fn main() -> io::Result<()> {
    let port: u16 = env::var("SD_HTTP_PORT").ok().and_then(|p| p.parse().ok()).unwrap_or(8601);
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for stream in listener.incoming().flatten() {
            thread::spawn(|| kitchen(stream));
        }
    });
    println!("server is listening on 127.0.0.1 port {port}");

    let mut client = TcpStream::connect(("127.0.0.1", port))?;
    client.write_all(b"GET /menu?table=7 HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")?;
    let mut answer = String::new();
    client.read_to_string(&mut answer)?;
    let (head, body) = answer.split_once("\r\n\r\n").unwrap_or((&answer, ""));
    println!("client got: {}", head.lines().next().unwrap_or("").trim_start_matches("HTTP/1.1 "));
    let kind = head.lines().find_map(|line| line.strip_prefix("Content-Type: "));
    println!("content type: {}", kind.unwrap_or("none"));
    println!("body: {}", body.trim());

    match TcpStream::connect(("127.0.0.1", port + 1)) {
        Err(e) if e.kind() == ErrorKind::ConnectionRefused => {
            println!("port {} answered: connection refused, no program listens there", port + 1);
        }
        other => println!("port {} gave a surprise: {other:?}", port + 1),
    }
    Ok(())
}
