// 1.4 Requirements, availability and scalability
// Program "stateless" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add rand redis in it.
// Save the file as src/main.rs and run it with cargo run.

// Two app servers, six users, one crash. First the sessions live in the memory of each server, then in Redis.
use redis::Commands;
use std::collections::HashMap;
use std::error::Error;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering::SeqCst};
use std::thread::{self, JoinHandle};
use std::{env, io};

type Outcome<T> = Result<T, Box<dyn Error + Send + Sync>>;

enum Sessions {
    Memory(HashMap<String, String>),
    Shared(redis::Connection),
}

impl Sessions {
    fn save(&mut self, session: &str, name: &str) -> Outcome<()> {
        match self {
            Sessions::Memory(map) => {
                map.insert(session.to_string(), name.to_string());
            }
            Sessions::Shared(store) => store.set_ex::<_, _, ()>(format!("session:{session}"), name, 1800)?,
        }
        Ok(())
    }

    fn find(&mut self, session: &str) -> Outcome<Option<String>> {
        Ok(match self {
            Sessions::Memory(map) => map.get(session).cloned(),
            Sessions::Shared(store) => store.get(format!("session:{session}"))?,
        })
    }
}

fn answer(client: &mut TcpStream, sessions: &mut Sessions) -> Outcome<()> {
    let mut bytes = [0; 1024];
    let length = client.read(&mut bytes)?; // a request this short arrives in one piece
    let request = String::from_utf8_lossy(&bytes[..length]);
    let path = request.split(' ').nth(1).unwrap_or("/");
    let (what, value) = path.trim_start_matches('/').split_once('/').unwrap_or((path, ""));
    let (status, text) = if what == "login" {
        let session = format!("{:032x}", rand::random::<u128>());
        sessions.save(&session, value)?;
        (200, session)
    } else {
        match sessions.find(value)? {
            Some(name) => (200, name),
            None => (401, "please log in".to_string()),
        }
    };
    let head = format!("HTTP/1.1 {status} -\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", text.len());
    client.write_all((head + &text).as_bytes())?;
    Ok(())
}

struct AppServer {
    port: u16,
    stop: Arc<AtomicBool>,
    thread: JoinHandle<()>,
}

impl AppServer {
    fn start(port: u16, mut sessions: Sessions) -> io::Result<Self> {
        let listener = TcpListener::bind(("127.0.0.1", port))?;
        let stop = Arc::new(AtomicBool::new(false));
        let stopped = stop.clone();
        let thread = thread::spawn(move || {
            for mut client in listener.incoming().flatten() {
                if stopped.load(SeqCst) {
                    return; // the listener and the sessions are dropped here
                }
                if let Err(error) = answer(&mut client, &mut sessions) {
                    eprintln!("a request failed: {error}");
                }
            }
        });
        Ok(AppServer { port, stop, thread })
    }

    fn crash(self) {
        self.stop.store(true, SeqCst);
        let _ = TcpStream::connect(("127.0.0.1", self.port)); // wakes the thread, which waits for a visitor
        let _ = self.thread.join();
    }
}

fn ask(port: u16, path: &str) -> Outcome<(u16, String)> {
    let mut server = TcpStream::connect(("127.0.0.1", port))?;
    server.write_all(format!("GET {path} HTTP/1.1\r\nHost: shop\r\n\r\n").as_bytes())?; // in one piece
    let mut text = String::new();
    server.read_to_string(&mut text)?;
    let status = text.split(' ').nth(1).ok_or("no status")?.parse()?;
    let body = text.split_once("\r\n\r\n").map_or("", |(_, body)| body);
    Ok((status, body.to_string()))
}

fn main() -> Outcome<()> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let ports = [port, port + 100];
    let store = redis::Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?;
    for shared in [false, true] {
        println!("sessions in {}", if shared { "Redis, shared by all servers" } else { "the memory of each server" });
        let mut servers = HashMap::new();
        for port in ports {
            let sessions = if shared { Sessions::Shared(store.get_connection()?) } else { Sessions::Memory(HashMap::new()) };
            servers.insert(port, AppServer::start(port, sessions)?);
        }
        let mut users = Vec::new();
        for (i, name) in ["asha", "bilal", "chen", "dina", "emil", "farah"].into_iter().enumerate() {
            let home = ports[i % 2];
            let (_, session) = ask(home, &format!("/login/{name}"))?;
            users.push((name, home, session));
        }
        if let Some(dead) = servers.remove(&ports[1]) {
            dead.crash();
        }
        let mut out = 0;
        for (name, home, session) in &users {
            let port = if servers.contains_key(home) { *home } else { ports[0] };
            let (status, text) = ask(port, &format!("/me/{session}"))?;
            out += u32::from(status != 200);
            println!("  {name:6} {}  -> {status} {text}", if port != *home { "moved" } else { "stays" });
        }
        println!("  logged out by the crash: {out} of {}", users.len());
        servers.into_values().for_each(AppServer::crash);
    }
    Ok(())
}
