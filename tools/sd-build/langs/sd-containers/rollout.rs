//@note The program starts itself again as a second process for every copy. The customers are a thread, and a Mutex protects the list that they read while the rollout changes it. HTTP is written by hand here, and in a real project axum does it.
// A tiny Deployment and Service: three copies of a real web server are replaced while customers keep asking.
use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::process::{Child, Command};
use std::sync::atomic::{AtomicBool, AtomicU16, Ordering::Relaxed};
use std::sync::{Mutex, PoisonError};
use std::time::{Duration, Instant};
use std::{env, thread};

const fn ms(n: u64) -> Duration {
    Duration::from_millis(n)
}

/// The web server. This part runs in a process of its own.
fn serve(port: u16, version: &str, warm_up: Duration) -> io::Result<()> {
    let born = Instant::now();
    for stream in TcpListener::bind(("127.0.0.1", port))?.incoming() {
        let mut stream = stream?;
        let mut lines = BufReader::new(&stream).lines();
        while lines.next().transpose()?.is_some_and(|line| !line.is_empty()) {} // skip the request
        //@ While it warms up, the server answers 503: not now.
        let status = if born.elapsed() > warm_up { "200 OK" } else { "503 Service Unavailable" }; // it loads its data first
        write!(stream, "HTTP/1.1 {status}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{version}", version.len())?;
    }
    Ok(())
}

/// Returns the status and the text, and an error if nobody is there.
fn ask(port: u16) -> io::Result<(u16, String)> {
    let mut stream = TcpStream::connect_timeout(&SocketAddr::from(([127, 0, 0, 1], port)), ms(1000))?;
    stream.set_read_timeout(Some(ms(1000)))?;
    write!(stream, "GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")?;
    let mut answer = String::new();
    stream.read_to_string(&mut answer)?;
    let (head, text) = answer.split_once("\r\n\r\n").ok_or(ErrorKind::UnexpectedEof)?;
    let status = head.split(' ').nth(1).and_then(|s| s.parse().ok()).ok_or(ErrorKind::InvalidData)?;
    Ok((status, text.to_string()))
}

struct Pod {
    port: u16,
    process: Child,
}

impl Pod {
    fn new(version: &str) -> io::Result<Pod> {
        static COUNT: AtomicU16 = AtomicU16::new(0);
        let first: u16 = env::var("SD_HTTP_PORT").ok().and_then(|port| port.parse().ok()).unwrap_or(8601);
        let port = first + COUNT.fetch_add(1, Relaxed) % 8;
        let process = Command::new(env::current_exe()?).args([&port.to_string(), version, "600"]).spawn()?;
        Ok(Pod { port, process })
    }

    fn ready(&self) -> bool {
        //@ The readiness probe is an ordinary request, and 200 means ready.
        ask(self.port).is_ok_and(|(status, _)| status == 200) // the readiness probe
    }

    fn wait_ready(&self) {
        while !self.ready() {
            thread::sleep(ms(50));
        }
    }

    fn stop(&mut self) -> io::Result<()> {
        Command::new("kill").args(["-TERM", &self.process.id().to_string()]).status()?;
        self.process.wait()?;
        Ok(())
    }
}

/// Goes round the list until the rollout is over. Returns the good answers of v1 and v2 and the bad ones.
fn customers(listed: &Mutex<Vec<u16>>, going: &AtomicBool) -> (u32, u32, u32) {
    let (mut v1, mut v2, mut bad) = (0, 0, 0);
    for n in 1.. {
        if !going.load(Relaxed) {
            break;
        }
        //@ The customers go round the list, one copy after another.
        let port = listed.lock().unwrap_or_else(PoisonError::into_inner)[n % 3];
        match ask(port) {
            Ok((200, text)) if text == "v1" => v1 += 1,
            Ok((200, _)) => v2 += 1,
            _ => bad += 1,
        }
        thread::sleep(ms(10));
    }
    (v1, v2, bad)
}

fn replace(pods: &mut [Pod], listed: &Mutex<Vec<u16>>, careful: bool) -> io::Result<()> {
    for (i, place) in pods.iter_mut().enumerate() {
        //@ The new copy starts beside the old one, so for a moment there are four.
        let fresh = Pod::new("v2")?;
        //@ The only difference between the two passes.
        if careful {
            fresh.wait_ready(); // only a warm copy is put on the list
        }
        //@ The old copy leaves the list first and is stopped a moment later.
        listed.lock().unwrap_or_else(PoisonError::into_inner)[i] = fresh.port;
        let mut old = std::mem::replace(place, fresh);
        thread::sleep(ms(200)); // let running requests finish
        old.stop()?;
    }
    thread::sleep(ms(300));
    Ok(())
}

fn rollout(careful: bool) -> io::Result<(u32, u32, u32)> {
    let mut pods = vec![Pod::new("v1")?, Pod::new("v1")?, Pod::new("v1")?];
    pods.iter().for_each(Pod::wait_ready);
    //@ The list is the Service. Customers only ever ask copies on this list.
    let listed = Mutex::new(pods.iter().map(|p| p.port).collect()); // the Service: who may get requests
    let going = AtomicBool::new(true);
    let seen = thread::scope(|scope| {
        let walking = scope.spawn(|| customers(&listed, &going));
        let result = replace(&mut pods, &listed, careful);
        going.store(false, Relaxed);
        result.and(walking.join().map_err(|_| io::Error::other("the customers panicked")))
    });
    for p in &mut pods {
        p.stop()?;
    }
    seen
}

fn main() -> io::Result<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    if let [port, version, warm_up] = args.as_slice() {
        let number = |text: &str| text.parse::<u64>().map_err(io::Error::other);
        return serve(number(port)? as u16, version, ms(number(warm_up)?));
    }
    for careful in [false, true] {
        let (v1, v2, bad) = rollout(careful)?;
        let title = if careful { "with a readiness probe:   " } else { "without a readiness probe:" };
        let failed = match bad {
            0 => "none".to_string(),
            1..=20 => bad.to_string(),
            _ => "dozens".to_string(),
        };
        println!("{title} served by v1 and by v2: {}   failed requests: {failed}", v1 > 0 && v2 > 0);
    }
    Ok(())
}
