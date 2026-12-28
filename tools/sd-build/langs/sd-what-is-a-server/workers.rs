//@note The server is a loop over a TcpListener from the standard library, so the difference between the two styles is one line: call the handler, or start a thread that calls it.
// Five requests at once against a server that handles one at a time, then against one that
// starts a thread per request. Each request waits 0.2 s, as if it were waiting for a database.
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::time::{Duration, Instant};
use std::{env, thread};

fn slow(mut stream: TcpStream) -> io::Result<()> {
    let mut lines = BufReader::new(stream.try_clone()?).lines();
    while lines.next().transpose()?.is_some_and(|line| !line.is_empty()) {} // read the request
    //@ Every request sleeps 0.2 s, like a wait for the database. The processor is idle during the sleep.
    thread::sleep(Duration::from_millis(200));
    stream.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
}

fn one_request(port: u16) -> io::Result<()> {
    let mut client = TcpStream::connect(("127.0.0.1", port))?;
    client.write_all(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")?;
    client.read_to_string(&mut String::new())?;
    Ok(())
}

fn five_at_once(port: u16) -> Duration {
    let start = Instant::now();
    //@ Five clients at the same moment, each in its own thread. The scope waits for all of them.
    thread::scope(|s| {
        for _ in 0..5 {
            s.spawn(|| one_request(port).expect("the request failed"));
        }
    });
    start.elapsed()
}

fn main() -> io::Result<()> {
    let port: u16 = env::var("SD_HTTP_PORT").ok().and_then(|p| p.parse().ok()).unwrap_or(8601);
    for (name, thread_each) in [("one request at a time", false), ("a thread per request", true)] {
        let listener = TcpListener::bind(("127.0.0.1", port))?;
        let server = thread::spawn(move || {
            for stream in listener.incoming().take(5).flatten() {
                //@ The only difference between the two servers: a new thread for the request, or not.
                if thread_each {
                    thread::spawn(|| slow(stream));
                } else if let Err(e) = slow(stream) {
                    println!("a request failed: {e}");
                }
            }
        });
        let took = five_at_once(port);
        server.join().expect("the server stopped with an error");
        println!("{name:24} 5 requests took {:.1} s", took.as_secs_f64());
    }
    Ok(())
}
