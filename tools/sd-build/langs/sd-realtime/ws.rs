//@note Threads and blocking sockets are enough here, and read_exact reads exactly as many bytes as we ask for. The crates sha1 and base64 make the proof of the handshake, and rand makes the masks. In a project take the crate tokio-tungstenite, or axum, which contains it.
// A WebSocket by hand: the handshake, one frame in each direction, a ping and a polite goodbye.
use base64::{Engine, prelude::BASE64_STANDARD};
use sha1::{Digest, Sha1};
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, error::Error, thread};

//@ Any server in the world uses this same text.
const MAGIC: &str = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"; // a constant from RFC 6455
const TEXT: u8 = 1;
const CLOSE: u8 = 8;
const PING: u8 = 9;
const PONG: u8 = 10;

fn accept(key: &str) -> String {
    BASE64_STANDARD.encode(Sha1::digest(format!("{key}{MAGIC}")))
}

fn xor(data: &[u8], mask: [u8; 4]) -> Vec<u8> {
    data.iter().zip(mask.iter().cycle()).map(|(byte, mask)| byte ^ mask).collect()
}

fn frame(kind: u8, data: &[u8], mask: Option<[u8; 4]>) -> Vec<u8> {
    let mut out = vec![0x80 | kind]; // 0x80: this frame is the whole message
    let bit = if mask.is_some() { 0x80 } else { 0 };
    match data.len() {
        size @ 0..126 => out.push(bit | size as u8),
        size @ 126..65536 => {
            out.push(bit | 126);
            out.extend((size as u16).to_be_bytes());
        }
        size => {
            out.push(bit | 127);
            out.extend((size as u64).to_be_bytes());
        }
    }
    match mask {
        Some(mask) => {
            out.extend(mask);
            out.extend(xor(data, mask));
        }
        None => out.extend(data),
    }
    out
}

struct Frame {
    kind: u8,
    data: Vec<u8>,
    masked: bool,
}

impl Frame {
    fn text(&self) -> String {
        String::from_utf8_lossy(&self.data).into_owned()
    }
}

fn take<const N: usize>(line: &mut impl Read) -> io::Result<[u8; N]> {
    let mut bytes = [0; N];
    line.read_exact(&mut bytes)?;
    Ok(bytes)
}

fn read_frame(line: &mut impl Read) -> io::Result<Frame> {
    let [a, b] = take(line)?;
    let size = match b & 127 {
        126 => u16::from_be_bytes(take(line)?) as usize,
        127 => u64::from_be_bytes(take(line)?) as usize,
        small => small as usize,
    };
    let masked = b & 0x80 != 0;
    let mask = if masked { take(line)? } else { [0; 4] };
    let mut data = vec![0; size];
    line.read_exact(&mut data)?;
    Ok(Frame { kind: a & 15, data: xor(&data, mask), masked })
}

/// Reads the lines up to the empty one.
fn read_head(line: &mut impl BufRead) -> io::Result<Vec<String>> {
    line.lines().take_while(|text| text.as_ref().map_or(true, |text| !text.is_empty())).collect()
}

fn serve(socket: TcpStream) -> Result<(), Box<dyn Error>> {
    let (mut line, mut out) = (BufReader::new(&socket), &socket);
    let head = read_head(&mut line)?;
    let header = |name: &str| head.iter().find_map(|text| text.strip_prefix(name)).unwrap_or("");
    //@ The browser writes here which page has opened the line. A page cannot fake it.
    if header("Origin: ") != "https://shop.example" {
        // a browser says which page wants to connect
        write!(out, "HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")?;
        return Ok(());
    }
    let proof = accept(header("Sec-WebSocket-Key: "));
    //@ From the next byte on, this connection no longer speaks HTTP.
    write!(out, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {proof}\r\n\r\n")?;
    loop {
        let got = read_frame(&mut line)?;
        match got.kind {
            TEXT => {
                println!("server got '{}', masked: {}", got.text(), got.masked);
                out.write_all(&frame(TEXT, format!("You said {}", got.text()).as_bytes(), None))?;
                //@ The server speaks without having been asked.
                out.write_all(&frame(PING, b"42", None))?; // nobody asked, the server just speaks
            }
            PONG => println!("server got a pong with {}", got.text()),
            //@ A polite end: the other side answers the close frame, and then the line goes down.
            CLOSE => {
                out.write_all(&frame(CLOSE, &got.data, None))?;
                return Ok(());
            }
            _ => {}
        }
    }
}

fn hello(port: u16, origin: &str) -> io::Result<BufReader<TcpStream>> {
    let mut socket = TcpStream::connect(("127.0.0.1", port))?;
    let key = "dGhlIHNhbXBsZSBub25jZQ=="; // random in real life, here the example of the RFC
    write!(
        socket,
        "GET /chat HTTP/1.1\r\nHost: shop.example\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\
         Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nOrigin: {origin}\r\n\r\n"
    )?;
    let mut line = BufReader::new(socket);
    let answer = read_head(&mut line)?;
    let proof = answer.iter().find(|text| text.contains("Accept"));
    println!("{} | {}", answer[0], proof.map_or("", String::as_str));
    Ok(line)
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for socket in listener.incoming().flatten() {
            thread::spawn(move || serve(socket).inspect_err(|error| eprintln!("a line broke: {error}")).is_ok());
        }
    });
    hello(port, "https://evil.example")?;
    let mut line = hello(port, "https://shop.example")?;
    let mut out = line.get_ref().try_clone()?;
    let raw = frame(TEXT, b"Hi", Some([0x37, 0xFA, 0x21, 0x3D]));
    let hex: Vec<String> = raw.iter().map(|byte| format!("{byte:02x}")).collect();
    println!("client sends the bytes {}", hex.join(" "));
    out.write_all(&raw)?;
    let reply = read_frame(&mut line)?;
    println!("client gets ({}, '{}')", reply.kind, reply.text());
    let ping = read_frame(&mut line)?;
    println!("client gets a ping with {}", ping.text());
    //@ Real clients take four new random bytes for every frame.
    out.write_all(&frame(PONG, &ping.data, Some(rand::random())))?;
    out.write_all(&frame(CLOSE, &1000_u16.to_be_bytes(), Some(rand::random())))?;
    let end = read_frame(&mut line)?;
    println!("client gets a close with code {}", u16::from_be_bytes([end.data[0], end.data[1]]));
    println!("overhead of a frame with 100 bytes from the server: {} bytes", frame(TEXT, &[b'x'; 100], None).len() - 100);
    Ok(())
}
