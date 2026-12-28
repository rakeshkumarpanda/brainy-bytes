//@note The few lines of HTTP are written by hand on a TcpStream, with one thread for each line. A real gateway in Rust uses the crate axum on top of Tokio, which holds thousands of open lines with few threads.
//@varies The times differ a little. The number of words that a model makes after the reader has left depends on how soon a closed line is noticed, so it can be one or two more or less than in the Python run.
// A gateway that passes on words while they are made. Three fake models on real sockets: one refuses, one hangs, one works.
use serde_json::{Value, json};
use std::collections::HashMap;
use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, LazyLock, Mutex};
use std::time::{Duration, Instant};
use std::{error::Error, thread};

/// How many words each request cost at the model.
static MADE: LazyLock<Mutex<HashMap<String, u64>>> = LazyLock::new(Mutex::default);

type Models = Arc<Mutex<Vec<(&'static str, u16)>>>;
type Event = (String, Value);

/// Reads the headers and then the JSON body of a request.
fn body(line: &TcpStream) -> io::Result<Value> {
    let mut reader = BufReader::new(line);
    let mut length = 0;
    loop {
        let mut header = String::new();
        reader.read_line(&mut header)?;
        if header.trim().is_empty() {
            break;
        }
        if let Some(value) = header.strip_prefix("Content-Length: ") {
            length = value.trim().parse().unwrap_or(0);
        }
    }
    Ok(serde_json::from_reader(reader.take(length))?)
}

fn begin(line: &mut TcpStream, status: &str) -> io::Result<()> {
    write!(line, "HTTP/1.1 {status}\r\nContent-Type: text/event-stream\r\nConnection: close\r\n\r\n")
}

fn send(line: &mut TcpStream, kind: &str, data: &Value) -> io::Result<()> {
    line.write_all(format!("event: {kind}\ndata: {data}\n\n").as_bytes())
}

/// Writes a word every 20 ms.
fn model(kind: &str, mut line: TcpStream) -> io::Result<()> {
    let ask = body(&line)?;
    if kind == "refuses" {
        return begin(&mut line, "503 Service Unavailable");
    }
    if kind == "hangs" {
        thread::sleep(Duration::from_millis(1500));
        return Ok(());
    }
    begin(&mut line, "200 OK")?;
    let (id, words) = (ask["id"].as_str().unwrap_or_default(), ask["words"].as_u64().unwrap_or(0));
    for n in 1..=words {
        //@ One word every 20 milliseconds.
        thread::sleep(Duration::from_millis(20));
        if ask["breaks_at"] == n {
            return Ok(()); // the machine is gone in the middle of a sentence
        }
        MADE.lock().expect("lock").insert(id.to_string(), n);
        //@ Writing fails when nobody listens any more, and the question mark ends the function.
        send(&mut line, "word", &json!(format!("w{n}")))?;
    }
    send(&mut line, "end", &json!({"words": words}))
}

/// The events of one answer, one after the other. The line closes when this value is dropped.
struct Events(BufReader<TcpStream>);

impl Iterator for Events {
    type Item = io::Result<Event>;

    fn next(&mut self) -> Option<Self::Item> {
        let mut kind = String::new();
        loop {
            let mut text = String::new();
            match self.0.read_line(&mut text) {
                Ok(0) => return None,
                Err(e) => return Some(Err(e)),
                Ok(_) => {}
            }
            if let Some(value) = text.strip_prefix("event: ") {
                kind = value.trim().to_string();
            } else if let Some(value) = text.strip_prefix("data: ") {
                return Some(serde_json::from_str(value).map(|data| (kind, data)).map_err(io::Error::from));
            }
        }
    }
}

fn post(port: u16, ask: &Value, timeout: Duration) -> io::Result<Events> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    line.set_read_timeout(Some(timeout))?;
    let text = ask.to_string();
    write!(line, "POST / HTTP/1.1\r\nHost: gateway\r\nContent-Length: {}\r\n\r\n{text}", text.len())?;
    let mut reader = BufReader::new(line);
    let mut status = String::new();
    reader.read_line(&mut status)?;
    if status.contains(" 200 ") { Ok(Events(reader)) } else { Err(io::Error::other(status)) }
}

/// Asks one model and waits for its first word.
fn first_word(port: u16, ask: &Value) -> io::Result<(Event, Events)> {
    //@ Wait for the beginning at most 0.4 seconds.
    let mut stream = post(port, ask, Duration::from_millis(400))?;
    let first = stream.next().ok_or(ErrorKind::UnexpectedEof)??;
    Ok((first, stream))
}

fn gateway(models: &Models, mut line: TcpStream) -> io::Result<()> {
    let ask = body(&line)?;
    let mut tried = vec![];
    for (name, port) in models.lock().expect("lock").clone() {
        match first_word(port, &ask) {
            //@ The first word is here. Until this line another model could be asked.
            Ok((first, stream)) => {
                begin(&mut line, "200 OK")?;
                send(&mut line, "model", &json!({"name": name, "tried": tried}))?;
                return pass_on(line, &ask, first, stream);
            }
            Err(_) => tried.push(name), // it refused or was silent, so try the next one
        }
    }
    begin(&mut line, "503 Service Unavailable")
}

fn pass_on(mut line: TcpStream, ask: &Value, first: Event, stream: Events) -> io::Result<()> {
    let (mut gone, mut complete) = (false, false);
    for event in std::iter::once(Ok(first)).chain(stream) {
        let Ok((kind, data)) = event else { break };
        complete = kind == "end";
        //@ Every word is passed on at once.
        if !gone && send(&mut line, &kind, &data).is_err() {
            // the reader has left
            if ask["cancel"] != false {
                //@ The reader has left. The stream is dropped here, so the gateway hangs up on the model.
                return Ok(()); // so the model must stop as well
            }
            gone = true;
        }
    }
    if complete || gone {
        return Ok(());
    }
    //@ The answer broke off. The status 200 was sent long ago, so an event must say it.
    send(&mut line, "error", &json!("the answer broke off, please ask again"))
}

/// Starts a server with one thread for each line and returns its port.
fn serve(work: impl Fn(TcpStream) -> io::Result<()> + Send + Sync + 'static) -> io::Result<u16> {
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    let port = listener.local_addr()?.port();
    let work = Arc::new(work);
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            let work = work.clone();
            thread::spawn(move || work(line)); // an error means that nobody listens any more
        }
    });
    Ok(port)
}

/// Returns the number of words, and the seconds until the first word and until the end.
fn client(door: u16, ask: Value) -> io::Result<(u64, f64, f64)> {
    let start = Instant::now();
    let (mut words, mut first) = (0, 0.0);
    for event in post(door, &ask, Duration::from_secs(5))? {
        let (kind, data) = event?;
        match kind.as_str() {
            "model" => println!("  answered by {}, tried before: {}", data["name"].as_str().unwrap_or("?"), data["tried"]),
            "word" => {
                words += 1;
                if words == 1 {
                    first = start.elapsed().as_secs_f64();
                }
            }
            _ => println!("  {kind}: {data}"),
        }
        if ask["leaves_after"] == words {
            println!("  the reader closes the window after {words} words");
            break;
        }
    }
    Ok((words, first, start.elapsed().as_secs_f64()))
}

fn main() -> Result<(), Box<dyn Error>> {
    let models = Models::default();
    for name in ["refuses", "hangs", "works"] {
        let port = serve(move |line| model(name, line))?;
        models.lock().expect("lock").push((name, port));
    }
    let known = models.clone();
    let door = serve(move |line| gateway(&known, line))?;

    println!("a long answer");
    let (words, first, whole) = client(door, json!({"id": "long", "words": 100}))?;
    println!("  first word after {first:.1} s, all {words} words after {whole:.1} s");
    //@ From now on the healthy model is asked first.
    models.lock().expect("lock").reverse(); // the gateway has learned who works
    println!("the same, asked again");
    let (words, first, whole) = client(door, json!({"id": "again", "words": 100}))?;
    println!("  first word after {first:.2} s, all {words} words after {whole:.1} s");
    for cancel in [false, true] {
        println!("a reader who leaves, {}", if cancel { "and the model is stopped" } else { "and nobody tells the model" });
        let id = format!("left {cancel}");
        client(door, json!({"id": id, "words": 100, "leaves_after": 5, "cancel": cancel}))?;
        thread::sleep(Duration::from_millis(2600));
        println!("  words made by the model: {}", MADE.lock().expect("lock")[&id]);
    }
    println!("a machine that dies after 7 words");
    let (words, ..) = client(door, json!({"id": "broken", "words": 100, "breaks_at": 8}))?;
    println!("  words that the reader got: {words}");
    Ok(())
}
