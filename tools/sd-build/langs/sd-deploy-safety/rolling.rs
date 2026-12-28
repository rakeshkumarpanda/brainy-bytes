//@note The program starts itself again as a second process for every copy. The standard library of Rust cannot receive signals, so the program uses the crate tokio, and the six customers are its tasks. HTTP is written by hand here, and in a real project axum does it.
// Three real copies of a program behind a small balancer. We replace them one by one while customers keep coming.
use std::collections::{BTreeSet, HashMap};
use std::io::{self, ErrorKind};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering::Relaxed};
use std::sync::{Arc, Mutex, PoisonError};
use std::{env, time::Duration};
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::process::{Child, Command};
use tokio::signal::unix::{SignalKind, signal};
use tokio::task::JoinSet;
use tokio::time::{Instant, sleep, timeout};

const fn ms(n: u64) -> Duration {
    Duration::from_millis(n)
}

async fn answer(mut stream: TcpStream, version: Arc<str>) -> io::Result<()> {
    let mut lines = BufReader::new(&mut stream).lines();
    let first = lines.next_line().await?.unwrap_or_default();
    while lines.next_line().await?.is_some_and(|line| !line.is_empty()) {}
    let ready = first.starts_with("GET /ready ");
    if !ready {
        sleep(ms(30)).await;
    }
    let status = if ready && &*version == "v3" { "503 Service Unavailable" } else { "200 OK" }; // v3 never becomes ready
    let head = format!("HTTP/1.1 {status}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", version.len());
    stream.write_all((head + &version).as_bytes()).await
}

/// The app itself. This part runs in a process of its own.
async fn app(port: u16, version: &str) -> io::Result<()> {
    //@ A real program needs time before it can work.
    sleep(ms(400)).await; // start up: load code, fill caches
    let listener = TcpListener::bind(("127.0.0.1", port)).await?;
    let mut leave = signal(SignalKind::terminate())?;
    let mut running = JoinSet::new();
    loop {
        tokio::select! {
            _ = leave.recv() => break,
            arrived = listener.accept() => { running.spawn(answer(arrived?.0, version.into())); }
        }
    }
    drop(listener);
    //@ Waits for answers that have begun, and then the process ends.
    running.join_all().await;
    Ok(())
}

fn start(port: u16, version: &str) -> io::Result<Child> {
    Command::new(env::current_exe()?).args([&port.to_string(), version]).kill_on_drop(true).spawn()
}

/// Returns the status and the version, and an error if nobody is there.
async fn get(port: u16, path: &str) -> io::Result<(u16, String)> {
    let mut stream = TcpStream::connect(("127.0.0.1", port)).await?;
    let request = format!("GET {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n");
    stream.write_all(request.as_bytes()).await?;
    let mut text = String::new();
    stream.read_to_string(&mut text).await?;
    let (head, body) = text.split_once("\r\n\r\n").ok_or(ErrorKind::UnexpectedEof)?;
    let status = head.split(' ').nth(1).and_then(|s| s.parse().ok()).ok_or(ErrorKind::InvalidData)?;
    Ok((status, body.to_string()))
}

async fn ask(port: u16, path: &str) -> (u16, String) {
    match timeout(ms(2000), get(port, path)).await {
        Ok(Ok(answer)) => answer,
        _ => (0, "nobody".to_string()),
    }
}

//@ We ask until the copy says yes, and we have limited patience.
async fn ready(port: u16) -> bool {
    let end = Instant::now() + ms(2000);
    while Instant::now() < end {
        if ask(port, "/ready").await.0 == 200 {
            return true;
        }
        sleep(ms(50)).await;
    }
    false
}

/// The balancer deals out the customers to the copies in use, one after another.
#[derive(Default)]
struct Balancer {
    in_use: Mutex<Vec<u16>>,
    turn: AtomicUsize,
    stop: AtomicBool,
}

impl Balancer {
    fn next(&self) -> u16 {
        let in_use = self.in_use.lock().unwrap_or_else(PoisonError::into_inner);
        in_use[self.turn.fetch_add(1, Relaxed) % in_use.len()]
    }

    fn swap(&self, old_port: u16, new_port: u16) {
        let mut in_use = self.in_use.lock().unwrap_or_else(PoisonError::into_inner);
        //@ First the new copy comes in, then the old one goes out. The number of hands never falls.
        in_use.push(new_port);
        in_use.retain(|p| *p != old_port); // no new customers for the old copy
    }
}

async fn customer(balancer: Arc<Balancer>) -> Vec<(u16, String)> {
    let mut seen = Vec::new();
    while !balancer.stop.load(Relaxed) {
        seen.push(ask(balancer.next(), "/").await);
    }
    seen
}

async fn rollout(base: u16, title: &str, version: &str, careful: bool) -> io::Result<()> {
    let mut copies = HashMap::new();
    for port in base..base + 3 {
        copies.insert(port, start(port, "v1")?);
    }
    for port in base..base + 3 {
        assert!(ready(port).await, "the first copy on port {port} did not start");
    }
    let balancer = Arc::new(Balancer { in_use: Mutex::new((base..base + 3).collect()), ..Default::default() });
    let mut people = JoinSet::new();
    for _ in 0..6 {
        people.spawn(customer(balancer.clone()));
    }
    sleep(ms(300)).await;
    let mut result = "finished";
    for old_port in base..base + 3 {
        let new_port = old_port + 4;
        if !careful {
            if let Some(mut old) = copies.remove(&old_port) {
                //@ No goodbye. Requests that are being answered die with the process.
                old.kill().await?; // pull the plug
            }
            copies.insert(old_port, start(old_port, version)?); // the balancer knows nothing of all this
            sleep(ms(800)).await;
            continue;
        }
        copies.insert(new_port, start(new_port, version)?); // one more copy, so that nobody is missing
        if !ready(new_port).await {
            result = "stopped, the new copy never became ready";
            break;
        }
        balancer.swap(old_port, new_port);
        //@ The longest answer takes 0.03 seconds, so 0.2 is plenty.
        sleep(ms(200)).await; // drain: answers that have begun may finish
        if let Some(mut old) = copies.remove(&old_port) {
            let id = old.id().ok_or(ErrorKind::NotFound)?.to_string();
            Command::new("kill").args(["-TERM", &id]).status().await?;
            old.wait().await?;
        }
    }
    balancer.stop.store(true, Relaxed);
    let seen = people.join_all().await.concat();
    for copy in copies.values_mut() {
        copy.kill().await?;
    }
    let lost = seen.iter().filter(|(status, _)| *status != 200).count();
    let versions: BTreeSet<_> = seen.iter().filter(|(status, _)| *status == 200).map(|(_, who)| who).collect();
    let failed = if lost > 0 { format!("{:.0}%", 100.0 * lost as f64 / seen.len() as f64) } else { "none".to_string() };
    println!("{title}: {result}");
    println!("   answers from {versions:?}, failed: {failed}");
    Ok(())
}

#[tokio::main]
async fn main() -> io::Result<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    if let [port, version] = args.as_slice() {
        return app(port.parse().map_err(io::Error::other)?, version).await;
    }
    let base = env::var("SD_HTTP_PORT").ok().and_then(|port| port.parse().ok()).unwrap_or(8601);
    rollout(base, "pull the plug             ", "v2", false).await?;
    rollout(base, "ready first, then drain   ", "v2", true).await?;
    //@ The sick version.
    rollout(base, "a version that is not well", "v3", true).await
}
