//@note The crate tokio gives the sockets, and each server is a task that can be aborted. HTTP is only text on a socket, so this program reads and writes it by hand. A real edge server in Rust uses a crate such as hyper or pingora.
// A small edge server with a cache, in front of an origin. It obeys the Cache-Control header of the origin.
use std::collections::HashMap;
use std::error::Error;
use std::sync::atomic::{AtomicU32, Ordering::SeqCst};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use std::{env, io};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::time::sleep;

struct Menu {
    text: &'static str,
    version: u32,
}

struct StoredCopy {
    body: String,
    tag: String,
    max_age: Duration,
    time: Instant,
}

/// Finds a header line in the text of a request or an answer.
fn header<'a>(text: &'a str, name: &str) -> &'a str {
    let lines = text.lines().take_while(|line| !line.is_empty());
    lines.filter_map(|line| line.split_once(": ")).find(|(key, _)| *key == name).map_or("", |(_, value)| value)
}

fn body(text: &str) -> &str {
    text.split_once("\r\n\r\n").map_or("", |(_, body)| body)
}

/// Reads one short request, -> (the stream, the path, the whole text)
async fn next_request(listener: &TcpListener) -> io::Result<(TcpStream, String, String)> {
    let (mut stream, _) = listener.accept().await?;
    let mut bytes = [0; 2048];
    let length = stream.read(&mut bytes).await?;
    let text = String::from_utf8_lossy(&bytes[..length]).into_owned();
    let path = text.split(' ').nth(1).unwrap_or("/").to_string();
    Ok((stream, path, text))
}

async fn reply(mut to: TcpStream, status: &str, headers: &str, body: &str) -> io::Result<()> {
    let text = format!("HTTP/1.1 {status}\r\n{headers}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len());
    to.write_all(text.as_bytes()).await
}

async fn ask(port: u16, path: &str, tag: &str) -> io::Result<String> {
    let mut server = TcpStream::connect(("127.0.0.1", port)).await?;
    let question = if tag.is_empty() { String::new() } else { format!("If-None-Match: {tag}\r\n") };
    server.write_all(format!("GET {path} HTTP/1.1\r\nHost: shop\r\n{question}\r\n").as_bytes()).await?;
    let mut answer = String::new();
    server.read_to_string(&mut answer).await?;
    Ok(answer)
}

async fn origin(listener: TcpListener, menu: Arc<Mutex<Menu>>, asked: Arc<AtomicU32>) -> io::Result<()> {
    loop {
        let (client, path, request) = next_request(&listener).await?;
        asked.fetch_add(1, SeqCst);
        if path == "/account" {
            //@ A page for one person. The edge must not keep it.
            reply(client, "200 OK", "Cache-Control: private, no-store", "Asha, 3 orders").await?;
            continue;
        }
        let (text, tag) = {
            let menu = menu.lock().unwrap();
            (menu.text, format!("\"v{}\"", menu.version))
        };
        //@ The label of the menu: one second fresh, and usable for 60 seconds if the origin is down.
        let headers = format!("ETag: {tag}\r\nCache-Control: max-age=1, stale-if-error=60");
        if header(&request, "If-None-Match") == tag {
            //@ Not modified, the edge already has this version: only the header travels, no content.
            reply(client, "304 Not Modified", &headers, "").await?;
        } else {
            reply(client, "200 OK", &headers, text).await?;
        }
    }
}

async fn edge(listener: TcpListener, origin: u16) -> io::Result<()> {
    let mut store: HashMap<String, StoredCopy> = HashMap::new();
    loop {
        let (client, path, _) = next_request(&listener).await?;
        let copy = store.get_mut(&path);
        if let Some(copy) = &copy
            && copy.time.elapsed() < copy.max_age
        {
            //@ Fresh copy: the origin hears nothing.
            reply(client, "200 OK", "X-Cache: HIT", &copy.body).await?;
            continue;
        }
        //@ A stale copy is not thrown away. The edge asks whether its version is still the newest.
        let tag = copy.as_ref().map_or("", |copy| copy.tag.as_str());
        match (ask(origin, &path, tag).await, copy) {
            //@ The origin is dead, and an old menu is better than none.
            (Err(_), Some(copy)) => reply(client, "200 OK", "X-Cache: STALE", &copy.body).await?,
            (Err(_), None) => reply(client, "502 Bad Gateway", "X-Cache: ERROR", "no answer from the origin").await?,
            (Ok(answer), Some(copy)) if answer.starts_with("HTTP/1.1 304") => {
                copy.time = Instant::now(); // not modified: the copy is good again
                reply(client, "200 OK", "X-Cache: REVALIDATED", &copy.body).await?;
            }
            (Ok(answer), _) => {
                let rules = header(&answer, "Cache-Control");
                let age = rules.split(", ").find_map(|rule| rule.strip_prefix("max-age=")?.parse().ok());
                let body = body(&answer).to_string();
                reply(client, "200 OK", "X-Cache: MISS", &body).await?;
                //@ Store it only if the label allows it.
                if let Some(seconds) = age
                    && !rules.contains("private")
                    && !rules.contains("no-store")
                {
                    let tag = header(&answer, "ETag").to_string();
                    store.insert(path, StoredCopy { body, tag, max_age: Duration::from_secs(seconds), time: Instant::now() });
                }
            }
        }
    }
}

struct Visitor {
    edge: u16,
    asked: Arc<AtomicU32>, // requests that reached the origin
}

impl Visitor {
    async fn get(&self, path: &str) -> io::Result<()> {
        let before = self.asked.load(SeqCst);
        let answer = ask(self.edge, path, "").await?;
        let status = answer.split(' ').nth(1).unwrap_or("");
        let asked = if self.asked.load(SeqCst) > before { "yes" } else { "no " };
        println!("  GET {path:9} {status} {:12} origin asked: {asked}  {}", header(&answer, "X-Cache"), body(&answer));
        Ok(())
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let menu = Arc::new(Mutex::new(Menu { text: "soup 90, tea 20", version: 1 }));
    let visitor = Visitor { edge: port, asked: Arc::new(AtomicU32::new(0)) };
    let origin_listener = TcpListener::bind(("127.0.0.1", port + 100)).await?;
    let edge_listener = TcpListener::bind(("127.0.0.1", port)).await?;
    let origin = tokio::spawn(origin(origin_listener, menu.clone(), visitor.asked.clone()));
    tokio::spawn(edge(edge_listener, port + 100));
    let too_old = Duration::from_millis(1100);

    println!("the first two visitors");
    visitor.get("/menu").await?;
    visitor.get("/menu").await?;
    sleep(too_old).await;
    println!("after the copy is too old");
    visitor.get("/menu").await?;
    visitor.get("/menu").await?;
    *menu.lock().unwrap() = Menu { text: "soup 95, tea 20", version: 2 };
    println!("the menu has changed at the origin");
    visitor.get("/menu").await?;
    sleep(too_old).await;
    println!("a second later");
    visitor.get("/menu").await?;
    println!("a private page, twice");
    visitor.get("/account").await?;
    visitor.get("/account").await?;
    origin.abort();
    sleep(too_old).await;
    println!("the origin is down");
    visitor.get("/menu").await?;
    visitor.get("/account").await?;
    Ok(())
}
