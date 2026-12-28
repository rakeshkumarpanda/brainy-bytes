//@note HTTP is only text on a socket, so this program reads and writes it by hand, and the server answers one request after the other. A real server in Rust uses the crate axum with tower-sessions. The random bytes come from the crate rand, whose normal generator is safe for secrets.
// Sessions with a cookie: a random number in the browser, everything else on the server.
use base64::{Engine, prelude::BASE64_URL_SAFE_NO_PAD};
use redis::{Client, Commands, Connection};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{collections::HashSet, env, error::Error, thread};

type Res<T> = Result<T, Box<dyn Error>>;

const IDLE: i64 = 1800; // half an hour without a request ends the session

// the store holds only a fingerprint of the number
fn key(sid: &str) -> String {
    //@ If the store is stolen, the thief gets fingerprints and no usable numbers. A fast hash is fine here, since the number is random and cannot be guessed.
    format!("sess:{}", hex::encode(Sha256::digest(sid)))
}

fn open_session(r: &mut Connection, user: &str) -> redis::RedisResult<String> {
    //@ 32 random bytes. A small generator that you seed yourself would be wrong here, because its numbers can be predicted.
    let sid = BASE64_URL_SAFE_NO_PAD.encode(rand::random::<[u8; 32]>()); // 256 random bits
    r.hset::<_, _, _, ()>(key(&sid), "user", user)?;
    r.expire::<_, ()>(key(&sid), IDLE)?;
    r.sadd::<_, _, ()>(format!("sessions:{user}"), key(&sid))?;
    Ok(sid)
}

/// The status, the body and perhaps a cookie.
type Answer = (u16, Value, Option<String>);

fn act(r: &mut Connection, method: &str, path: &str, cookie: &str, origin: &str) -> redis::RedisResult<Answer> {
    let sid = cookie.split("; ").find_map(|cookie| cookie.strip_prefix("__Host-sid=")).unwrap_or("");
    let user: Option<String> = r.hget(key(sid), "user")?;
    if user.is_some() {
        //@ The idle clock starts again with each request.
        r.expire::<_, ()>(key(sid), IDLE)?; // still in use, so the half hour starts again
    }
    //@ A second lock beside SameSite for everything that changes something.
    if method == "POST" && origin != "https://shop.example" {
        return Ok((403, json!({"error": "foreign page"}), None));
    }
    // the password was checked before, see the login program
    if path == "/login" {
        //@ The number the browser came with is ignored.
        let fresh = open_session(r, "asha")?; // always a new number, never the one the browser came with
        let cookie = format!("__Host-sid={fresh}; Path=/; Secure; HttpOnly; SameSite=Lax");
        return Ok((200, json!({"hello": "asha"}), Some(cookie)));
    }
    let Some(user) = user else { return Ok((401, json!({"error": "please log in"}), None)) };
    if path == "/logout-everywhere" {
        let mut all: Vec<String> = r.smembers(format!("sessions:{user}"))?;
        all.push(format!("sessions:{user}"));
        r.del::<_, ()>(all)?;
        let cookie = "__Host-sid=; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=0";
        return Ok((200, json!({"bye": user}), Some(cookie.into())));
    }
    Ok((200, json!({"orders of": user}), None))
}

fn serve(line: TcpStream, r: &mut Connection) -> Res<()> {
    let mut head = vec![];
    for text in BufReader::new(&line).lines() {
        let text = text?;
        if text.is_empty() {
            break;
        }
        head.push(text);
    }
    let mut words = head.first().ok_or("an empty request")?.split(' ');
    let (method, path) = (words.next().unwrap_or(""), words.next().unwrap_or(""));
    let header = |name: &str| head.iter().find_map(|text| text.strip_prefix(name)).unwrap_or("");
    let (status, body, cookie) = act(r, method, path, header("Cookie: "), header("Origin: "))?;
    let cookie = cookie.map(|cookie| format!("Set-Cookie: {cookie}\r\n")).unwrap_or_default();
    let body = body.to_string();
    write!(&line, "HTTP/1.1 {status} Answer\r\n{cookie}Cache-Control: no-store\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len())?;
    Ok(())
}

struct Browser {
    port: u16,
    sid: String,
    flags: String,
}

impl Browser {
    fn go(&mut self, method: &str, path: &str, origin: &str) -> Res<String> {
        let mut line = TcpStream::connect(("127.0.0.1", self.port))?;
        write!(line, "{method} {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nCookie: __Host-sid={}\r\nOrigin: {origin}\r\n\r\n", self.sid)?;
        let mut text = String::new();
        line.read_to_string(&mut text)?;
        let (head, body) = text.split_once("\r\n\r\n").ok_or("no answer")?;
        if let Some((sid, flags)) = head.lines().find_map(|text| text.strip_prefix("Set-Cookie: __Host-sid=")?.split_once(';')) {
            (self.sid, self.flags) = (sid.into(), flags.into());
        }
        Ok(format!("{} {body}", head.split(' ').nth(1).unwrap_or("?")))
    }
}

fn main() -> Res<()> {
    let port: u16 = env::var("SD_HTTP_PORT").map_or(Ok(8601), |text| text.parse())?;
    let redis = Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?;
    let (mut r, mut own) = (redis.get_connection()?, redis.get_connection()?);
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            if let Err(problem) = serve(line, &mut own) {
                eprintln!("{problem}");
            }
        }
    });

    let (home, planted) = ("https://shop.example", "a-number-somebody-else-chose");
    let browser = |sid: &str| Browser { port, sid: sid.into(), flags: String::new() };
    let (mut laptop, mut phone) = (browser(planted), browser(""));
    println!("before the login:  {}", laptop.go("GET", "/orders", home)?);
    println!("login:             {} | the old number was kept: {}", laptop.go("POST", "/login", home)?, laptop.sid == planted);
    println!("the cookie:        {} characters |{}", laptop.sid.len(), laptop.flags);
    println!("orders:            {}", laptop.go("GET", "/orders", home)?);
    println!("a foreign page:    {}", laptop.go("POST", "/pay", "https://evil.example")?);
    phone.go("POST", "/login", home)?;
    let stored: HashSet<String> = r.smembers("sessions:asha")?;
    println!("sessions of asha:  {} | the store knows the number itself: {}", stored.len(), stored.iter().any(|s| s.contains(&laptop.sid)));
    println!("logout everywhere: {}", phone.go("POST", "/logout-everywhere", home)?);
    println!("the laptop now:    {}", laptop.go("GET", "/orders", home)?);
    Ok(())
}
