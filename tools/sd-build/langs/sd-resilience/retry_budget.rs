//@note HTTP is written by hand on both sides here, with one connection that is kept for all requests. In a real project hyper or axum and reqwest do this work.
// A client with a retry budget against a real server that counts what it receives.
use std::env;
use std::io::{BufRead, BufReader, ErrorKind, Result, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::SeqCst};
use std::thread;

static RECEIVED: AtomicU32 = AtomicU32::new(0);
static EVERYTHING_FAILS: AtomicBool = AtomicBool::new(false);

/// decides whether request number n fails
fn broken(n: u32) -> bool {
    //@ A normal day with small accidents, and a day on which nothing works.
    EVERYTHING_FAILS.load(SeqCst) || n % 20 == 0
}

/// Reads the lines up to the empty one. The first of them says what it is about.
fn read_head(reader: &mut impl BufRead) -> Result<Option<String>> {
    let head = reader.lines().take_while(|line| line.as_ref().map_or(true, |line| !line.is_empty()));
    Ok(head.collect::<Result<Vec<_>>>()?.into_iter().next())
}

fn shop(mut stream: TcpStream) -> Result<()> {
    let mut reader = BufReader::new(stream.try_clone()?);
    while read_head(&mut reader)?.is_some() {
        //@ The server counts every request, wanted or not.
        let number = RECEIVED.fetch_add(1, SeqCst) + 1;
        let status = if broken(number) { "503 Service Unavailable" } else { "200 OK" };
        stream.write_all(format!("HTTP/1.1 {status}\r\nContent-Length: 0\r\n\r\n").as_bytes())?;
    }
    Ok(())
}

struct Client {
    conn: BufReader<TcpStream>,
    tries: u32,
    most: Option<f64>,
    ratio: f64,
    tokens: f64,
}

impl Client {
    fn new(port: u16, tries: u32, most: Option<f64>) -> Result<Client> {
        let conn = BufReader::new(TcpStream::connect(("127.0.0.1", port))?);
        Ok(Client { conn, tries, most, ratio: 0.1, tokens: most.unwrap_or(0.0) })
    }

    fn once(&mut self) -> Result<bool> {
        self.conn.get_mut().write_all(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")?;
        let status = read_head(&mut self.conn)?.ok_or(ErrorKind::UnexpectedEof)?;
        Ok(status.contains(" 200 "))
    }

    fn get(&mut self) -> Result<bool> {
        for _ in 0..self.tries {
            let ok = self.once()?;
            //@ The client without a budget goes on, whatever happens.
            let Some(most) = self.most else {
                if ok {
                    return Ok(true);
                }
                continue;
            };
            if ok {
                //@ A success earns a tenth of a token.
                self.tokens = most.min(self.tokens + self.ratio);
                return Ok(true);
            }
            //@ A failure costs a whole one.
            self.tokens = (self.tokens - 1.0).max(0.0);
            //@ Half empty: report the failure and do not repeat.
            if self.tokens <= most / 2.0 {
                return Ok(false);
            }
        }
        Ok(false)
    }
}

fn main() -> Result<()> {
    let port = env::var("SD_HTTP_PORT").ok().and_then(|port| port.parse().ok()).unwrap_or(8601);
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for stream in listener.incoming().flatten() {
            thread::spawn(|| shop(stream));
        }
    });
    for (day, everything) in [("one failure in 20", false), ("everything fails", true)] {
        EVERYTHING_FAILS.store(everything, SeqCst);
        println!("{day}");
        for (name, tries, most) in [("no retries at all", 1, None), ("up to 4 tries", 4, None), ("4 tries with a budget", 4, Some(10.0))] {
            RECEIVED.store(0, SeqCst);
            let mut client = Client::new(port, tries, most)?;
            let mut good = 0;
            for _ in 0..200 {
                good += u32::from(client.get()?);
            }
            println!("  {name:22} 200 clicks, {good:3} succeeded, the server received {}", RECEIVED.load(SeqCst));
        }
    }
    Ok(())
}
