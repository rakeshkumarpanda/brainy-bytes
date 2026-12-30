//@note The Rust standard library has sockets and no web server, and real services take a crate such as axum. This program writes and reads the few lines of HTTP by itself, so you can see what a web server does under the surface.
// A real web server in about 40 lines: it listens on a port, reads requests and answers them.
use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, thread};

fn kitchen(mut stream: TcpStream) -> io::Result<()> {
    let mut lines = BufReader::new(stream.try_clone()?).lines();
    let first = lines.next().unwrap_or(Ok(String::new()))?;
    //@ The headers of the request end with an empty line.
    while lines.next().transpose()?.is_some_and(|line| !line.is_empty()) {}
    let mut words = first.split(' ');
    let (method, target) = (words.next().unwrap_or(""), words.next().unwrap_or(""));
    //@ The server prints each request it sees, so you can watch the order of events.
    println!("server saw: {method} {target} from {}", stream.peer_addr()?.ip());
    //@ The body is only text. The server decides what to send back.
    let body = format!("Hello from the server. You asked for {target}\n");
    //@ Status line: 200 means OK. The headers follow, then an empty line, then the body.
    write!(
        stream,
        "HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
        body.len()
    )
}

fn main() -> io::Result<()> {
    //@ The port comes from the environment, so you can choose a free one.
    let port: u16 = env::var("SD_HTTP_PORT").ok().and_then(|p| p.parse().ok()).unwrap_or(8601);
    //@ Listen on 127.0.0.1, your own machine.
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    //@ A background thread waits for connections and starts one more thread for each of them.
    thread::spawn(move || {
        for stream in listener.incoming().flatten() {
            thread::spawn(|| kitchen(stream));
        }
    });
    println!("server is listening on 127.0.0.1 port {port}");

    //@ The client side: open a TCP connection to the same address and port.
    let mut client = TcpStream::connect(("127.0.0.1", port))?;
    //@ Send one request line with a method and a path, one header and the empty line.
    client.write_all(b"GET /menu?table=7 HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")?;
    let mut answer = String::new();
    client.read_to_string(&mut answer)?;
    let (head, body) = answer.split_once("\r\n\r\n").unwrap_or((&answer, ""));
    println!("client got: {}", head.lines().next().unwrap_or("").trim_start_matches("HTTP/1.1 "));
    let kind = head.lines().find_map(|line| line.strip_prefix("Content-Type: "));
    println!("content type: {}", kind.unwrap_or("none"));
    println!("body: {}", body.trim());

    //@ A port with no program behind it refuses the connection straight away.
    match TcpStream::connect(("127.0.0.1", port + 1)) {
        Err(e) if e.kind() == ErrorKind::ConnectionRefused => {
            println!("port {} answered: connection refused, no program listens there", port + 1);
        }
        other => println!("port {} gave a surprise: {other:?}", port + 1),
    }
    Ok(())
}
