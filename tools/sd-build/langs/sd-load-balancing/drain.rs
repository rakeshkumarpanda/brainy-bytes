//@note The servers and the users are tasks of the crate tokio. A server that is switched off is a task that is aborted. The tasks of its connections end with it, so all of them break. The times are in milliseconds, and the 0.3 seconds of the text are the number 300 here.
// A release: server B is replaced while eight users keep sending requests that take 50 ms each.
// First B is simply switched off. Then it is drained: no new requests, finish the old ones, stop.
use std::error::Error;
use std::sync::atomic::{AtomicU32, Ordering::SeqCst};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use std::{env, io};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::task::{JoinHandle, JoinSet};
use tokio::time::{Instant, sleep};

const MS: Duration = Duration::from_millis(1);

async fn answer(mut client: TcpStream) -> io::Result<()> {
    let mut request = [0; 1024];
    client.read(&mut request).await?; // one short request without a body
    sleep(50 * MS).await;
    client.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok").await
}

async fn start(port: u16) -> io::Result<JoinHandle<()>> {
    let listener = TcpListener::bind(("127.0.0.1", port)).await?;
    Ok(tokio::spawn(async move {
        let mut open = JoinSet::new(); // belongs to this task, so it ends together with it
        while let Ok((client, _)) = listener.accept().await {
            open.spawn(answer(client));
        }
    }))
}

async fn request(port: u16) -> io::Result<bool> {
    //@ A refused or broken connection is a failed request for the user. Here it comes back as an error or as an empty answer.
    let mut server = TcpStream::connect(("127.0.0.1", port)).await?;
    server.write_all(b"GET / HTTP/1.1\r\nHost: shop\r\n\r\n").await?;
    let mut text = String::new();
    server.read_to_string(&mut text).await?;
    Ok(text.starts_with("HTTP/1.1 200"))
}

struct Balancer {
    pool: Mutex<Vec<u16>>, // where the balancer sends new requests
    open_on_b: AtomicU32,
    ok: AtomicU32,
    failed: AtomicU32,
}

impl Balancer {
    fn pick(&self, i: usize, b: u16) -> u16 {
        let pool = self.pool.lock().unwrap();
        //@ The balancer picks a server from the pool, in turn.
        let port = pool[i % pool.len()];
        if port == b {
            self.open_on_b.fetch_add(1, SeqCst); // counted before the pool can change
        }
        port
    }
}

async fn user(n: usize, b: u16, balancer: Arc<Balancer>, stop: Instant) {
    let mut i = n;
    while Instant::now() < stop {
        let port = balancer.pick(i, b);
        i += 1;
        if request(port).await.unwrap_or(false) {
            balancer.ok.fetch_add(1, SeqCst);
        } else {
            balancer.failed.fetch_add(1, SeqCst);
            sleep(50 * MS).await;
        }
        if port == b {
            balancer.open_on_b.fetch_sub(1, SeqCst);
        }
    }
}

async fn release(polite: bool, a: u16, b: u16) -> io::Result<(u32, u32)> {
    let (server_a, server_b) = (start(a).await?, start(b).await?);
    let balancer = Arc::new(Balancer {
        pool: Mutex::new(vec![a, b]),
        open_on_b: AtomicU32::new(0),
        ok: AtomicU32::new(0),
        failed: AtomicU32::new(0),
    });
    let stop = Instant::now() + 1500 * MS;
    let users: JoinSet<()> = (0..8).map(|n| user(n, b, balancer.clone(), stop)).collect();
    sleep(400 * MS).await;
    if polite {
        //@ Step 1 of the polite way: leave the pool, so no new request comes.
        *balancer.pool.lock().unwrap() = vec![a];
        //@ Step 2: wait until nothing is open on B.
        while balancer.open_on_b.load(SeqCst) > 0 {
            sleep(5 * MS).await;
        }
    }
    //@ Step 3: now it can stop.
    server_b.abort();
    if !polite {
        //@ The rude way: the pool is corrected only after the checks have noticed.
        sleep(300 * MS).await; // the health check needs a moment to notice
        *balancer.pool.lock().unwrap() = vec![a];
    }
    users.join_all().await;
    server_a.abort();
    let _ = server_a.await; // now the ports are free again
    Ok((balancer.ok.load(SeqCst), balancer.failed.load(SeqCst)))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let base: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    for polite in [false, true] {
        let (ok, failed) = release(polite, base + 100, base + 200).await?;
        let title = if polite { "drained first" } else { "switched off " };
        let bad = if failed == 0 { "none".to_string() } else { failed.to_string() };
        println!("{title} -> failed requests: {bad} of about {}", (ok + failed + 5) / 10 * 10);
    }
    Ok(())
}
