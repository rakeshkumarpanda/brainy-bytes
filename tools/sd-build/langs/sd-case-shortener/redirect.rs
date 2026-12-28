//@note HTTP is only text on a socket, so the server and the browser write it by hand here. In a project the crates axum and reqwest do this work. The server thread and the main thread share two atomic values: whether the link was changed, and the number of clicks.
// A real little server that answers with 301 or 302, and a browser that remembers what it is allowed to remember.
use std::collections::HashMap;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::SeqCst};
use std::{env, error::Error, io, thread};

/// The rule of a link: the status and the header Cache-Control, if there is one.
type Rule = (&'static str, u16, Option<&'static str>);

//@ Three links with three kinds of answer.
const ANSWERS: [Rule; 3] = [("/a", 301, None), ("/b", 302, None), ("/c", 302, Some("private, max-age=90"))];

static MOVED: AtomicBool = AtomicBool::new(false); // has the owner changed the link already?
static SEEN: AtomicU32 = AtomicU32::new(0); // the clicks that reached the server

fn target() -> &'static str {
    if MOVED.load(SeqCst) { "/new" } else { "/old" }
}

fn serve(mut line: TcpStream) -> io::Result<()> {
    let mut lines = BufReader::new(line.try_clone()?).lines();
    let first = lines.next().unwrap_or(Ok(String::new()))?;
    while lines.next().transpose()?.is_some_and(|header| !header.is_empty()) {}
    let path = first.split(' ').nth(1).unwrap_or("");
    let Some((_, status, cache)) = ANSWERS.iter().find(|rule| rule.0 == path) else {
        return line.write_all(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
    };
    SEEN.fetch_add(1, SeqCst);
    let cache = cache.map_or(String::new(), |cache| format!("Cache-Control: {cache}\r\n"));
    //@ The browser goes where the header Location says.
    write!(line, "HTTP/1.1 {status} Moved\r\nLocation: {}\r\n{cache}Content-Length: 0\r\nConnection: close\r\n\r\n", target())
}

struct Browser {
    port: u16,
    memory: HashMap<String, (String, u32)>, // where to go, and until which second we may believe it
}

impl Browser {
    fn click(&mut self, path: &str, second: u32) -> Result<(String, String), Box<dyn Error>> {
        if let Some((place, until)) = self.memory.get(path)
            && second < *until
        {
            return Ok((place.clone(), "from memory".into()));
        }
        let mut line = TcpStream::connect(("127.0.0.1", self.port))?;
        write!(line, "GET {path} HTTP/1.1\r\nHost: sho.rt\r\n\r\n")?;
        let mut answer = String::new();
        line.read_to_string(&mut answer)?;
        let header = |name| answer.lines().find_map(|line| line.strip_prefix(name)).unwrap_or("");
        let status = answer.split(' ').nth(1).unwrap_or("");
        let place = header("Location: ").to_string();
        if let Some((_, age)) = header("Cache-Control: ").split_once("max-age=") {
            self.memory.insert(path.into(), (place.clone(), second + age.parse::<u32>()?));
        //@ No header is needed. This is the rule that surprises people.
        } else if status == "301" {
            // 301 may be kept without being asked to, 302 may not
            self.memory.insert(path.into(), (place.clone(), u32::MAX));
        }
        Ok((place, format!("asked, {status}")))
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            thread::spawn(|| serve(line));
        }
    });
    for (path, status, cache) in ANSWERS {
        let mut browser = Browser { port, memory: HashMap::new() };
        let mut wrong = 0;
        MOVED.store(false, SeqCst);
        SEEN.store(0, SeqCst);
        println!("{path} ({status}, {})", cache.unwrap_or("None"));
        // one click each minute, the link is changed after the third
        for n in 0..6 {
            //@ The owner changes the target in our table.
            if n == 3 {
                MOVED.store(true, SeqCst);
            }
            let (place, how) = browser.click(path, n * 60)?;
            let bad = place != target();
            wrong += u32::from(bad);
            println!("   {:3} s  {how:12} goes to {place}{}", n * 60, if bad { "   WRONG PAGE" } else { "" });
        }
        println!("   the server counted {} of 6 clicks, {wrong} went to the wrong page", SEEN.load(SeqCst));
    }
    Ok(())
}
