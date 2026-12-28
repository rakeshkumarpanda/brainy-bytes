//@note HTTP is only text on a socket, so this program reads and writes it by hand with the sockets of the standard library. A real store in Rust uses a crate such as hyper or axum, and a real client reqwest or the SDK of the cloud.
// A small object store that accepts a file in parts. The connection breaks once, and only one part is sent again.
use md5::Md5;
use sha2::{Digest, Sha256};
use std::collections::{HashMap, HashSet};
use std::error::Error;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::{env, io, thread};

const MB: usize = 1024 * 1024;
const PART: usize = 5 * MB;

struct Store {
    objects: HashMap<String, Vec<u8>>,               // finished objects
    uploads: HashMap<String, HashMap<u32, Vec<u8>>>, // uploads that are still open
    received: usize,
    break_once: HashSet<u32>, // part 3 breaks the first time
}

fn md5_hex(data: &[u8]) -> String {
    hex::encode(Md5::digest(data))
}

/// Reads the first line and the headers of a request or an answer. The names of the headers are in small letters.
fn read_head(stream: &mut impl BufRead) -> io::Result<(String, HashMap<String, String>)> {
    let mut first = String::new();
    stream.read_line(&mut first)?;
    let mut headers = HashMap::new();
    loop {
        let mut line = String::new();
        stream.read_line(&mut line)?;
        let Some((name, value)) = line.trim_end().split_once(": ") else { break };
        headers.insert(name.to_lowercase(), value.to_string());
    }
    Ok((first, headers))
}

fn length(headers: &HashMap<String, String>) -> usize {
    headers.get("content-length").and_then(|text| text.parse().ok()).unwrap_or(0)
}

fn field<'a>(query: &'a str, name: &str) -> &'a str {
    query.split('&').filter_map(|pair| pair.split_once('=')).find(|(key, _)| *key == name).map_or("", |(_, value)| value)
}

impl Store {
    /// Answers one request. No answer means: cut the connection.
    fn handle(&mut self, stream: &mut impl BufRead) -> io::Result<Option<(u16, Vec<u8>)>> {
        let (first, headers) = read_head(stream)?;
        let mut words = first.split(' ');
        let (method, target) = (words.next().unwrap_or(""), words.next().unwrap_or("/"));
        let (path, query) = target.split_once('?').unwrap_or((target, ""));
        let id = field(query, "uploadId");
        let size = length(&headers);
        if method == "GET" {
            return Ok(Some(self.objects.get(path).map_or((404, b"no such object".to_vec()), |data| (200, data.clone()))));
        }
        if query == "uploads" {
            // step 1: open an upload
            //@ Step one. The store opens an upload and remembers which parts arrive.
            self.uploads.insert("u1".into(), HashMap::new());
            return Ok(Some((200, b"u1".to_vec())));
        }
        if method == "PUT" {
            // step 2: one part, in any order
            let n: u32 = field(query, "partNumber").parse().unwrap_or(0);
            let breaks = self.break_once.remove(&n);
            let mut data = vec![0; if breaks { size / 2 } else { size }];
            stream.read_exact(&mut data)?;
            self.received += data.len();
            if breaks {
                //@ The accident: half of the part is read, and then the connection is closed.
                return Ok(None);
            }
            let tag = md5_hex(&data);
            //@ The client sends a fingerprint along. A damaged part is refused at once.
            if headers.get("x-md5") != Some(&tag) {
                return Ok(Some((400, b"damaged on the way".to_vec())));
            }
            let Some(parts) = self.uploads.get_mut(id) else { return Ok(Some((404, b"no such upload".to_vec()))) };
            //@ The part is kept under its number. The same number again replaces it.
            parts.insert(n, data);
            return Ok(Some((200, tag.into_bytes())));
        }
        let mut body = vec![0; size];
        stream.read_exact(&mut body)?;
        let listed: Vec<(u32, String)> = serde_json::from_slice(&body)?;
        let parts = self.uploads.get(id); // step 3: put the parts together
        let find = |(n, tag): &(u32, String)| parts?.get(n).filter(|part| md5_hex(part) == *tag);
        let Some(all) = listed.iter().map(find).collect::<Option<Vec<_>>>() else {
            return Ok(Some((400, b"a part is missing or different".to_vec())));
        };
        let whole: Vec<u8> = all.into_iter().flatten().copied().collect();
        let digest = hex::encode(Sha256::digest(&whole));
        //@ The one moment in which the object begins to exist.
        self.objects.insert(path.to_string(), whole);
        self.uploads.remove(id);
        Ok(Some((200, digest.into_bytes())))
    }
}

fn serve(listener: TcpListener, store: Arc<Mutex<Store>>) {
    for stream in listener.incoming().flatten() {
        let mut stream = BufReader::new(stream);
        // the stream is closed at the end of each round, with or without an answer
        if let Ok(Some((status, data))) = store.lock().unwrap().handle(&mut stream) {
            let head = format!("HTTP/1.1 {status} -\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", data.len());
            let to = stream.get_mut();
            let _ = to.write_all(head.as_bytes()).and_then(|_| to.write_all(&data)); // the client may be gone
        }
    }
}

fn call(port: u16, method: &str, path: &str, body: &[u8]) -> io::Result<(u16, String)> {
    let mut stream = TcpStream::connect(("127.0.0.1", port))?;
    let head = format!("{method} {path} HTTP/1.1\r\nHost: store\r\nContent-Length: {}\r\nX-MD5: {}\r\n\r\n", body.len(), md5_hex(body));
    stream.write_all(head.as_bytes())?;
    stream.write_all(body)?;
    let mut stream = BufReader::new(stream);
    let (first, headers) = read_head(&mut stream)?;
    let status = first.split(' ').nth(1).and_then(|text| text.parse().ok()).ok_or(io::ErrorKind::UnexpectedEof)?;
    let mut data = vec![0; length(&headers)];
    stream.read_exact(&mut data)?;
    Ok((status, String::from_utf8_lossy(&data).into_owned()))
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let empty = Store { objects: HashMap::new(), uploads: HashMap::new(), received: 0, break_once: HashSet::from([3]) };
    let store = Arc::new(Mutex::new(empty));
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let shared = store.clone();
    thread::spawn(move || serve(listener, shared));

    let video: Vec<u8> = (0..22 * MB / 32).flat_map(|i| Sha256::digest(i.to_string())).collect();
    println!("the video has {} MB", video.len() / MB);
    let (_, upload) = call(port, "POST", "/video.mp4?uploads", b"")?;
    let mut tags = Vec::new();
    for (n, piece) in (1..).zip(video.chunks(PART)) {
        //@ Only this one part is tried again.
        for attempt in 1..=3 {
            match call(port, "PUT", &format!("/video.mp4?partNumber={n}&uploadId={upload}"), piece) {
                Ok((status, tag)) => {
                    println!("  part {n}, {} MB, attempt {attempt}: {status}", piece.len() / MB);
                    tags.push((n, tag));
                    break;
                }
                Err(_) => println!("  part {n}, attempt {attempt}: the connection broke"),
            }
        }
    }
    println!("before the last step: {}", call(port, "GET", "/video.mp4", b"")?.0);
    let list = serde_json::to_vec(&tags)?;
    let (status, digest) = call(port, "POST", &format!("/video.mp4?uploadId={upload}"), &list)?;
    println!("complete: {status}  after it: {}", call(port, "GET", "/video.mp4", b"")?.0);
    println!("same content: {}", digest == hex::encode(Sha256::digest(&video)));
    let received = store.lock().unwrap().received;
    println!("sent {:.1} MB for a file of {} MB", received as f64 / MB as f64, video.len() / MB);
    Ok(())
}
