//@note The server and the client speak HTTP over plain sockets from the standard library. The answer leaves in a single call of write_all, so the headers and the body travel together, which is what wbufsize = -1 does in Python.
//@varies Every request is timed on your computer, so the times differ a little. The 15 slow requests are other ones than in Python.
// 1,000 real requests to a local server. Most answer at once, a few hit a slow path, as real services do.
use std::collections::HashSet;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::time::{Duration, Instant};
use std::{env, thread};

/// A small random generator with a seed (SplitMix64), because the standard library has none.
fn random_below(state: &mut u64, below: u64) -> u64 {
    *state = state.wrapping_add(0x9e37_79b9_7f4a_7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    (z ^ (z >> 31)) % below
}

/// Reads the lines up to the empty line and gives back the first one.
fn read_head(stream: &mut BufReader<TcpStream>) -> io::Result<String> {
    let mut first = String::new();
    stream.read_line(&mut first)?;
    let mut line = first.clone();
    while !line.trim().is_empty() {
        line.clear();
        stream.read_line(&mut line)?;
    }
    Ok(first)
}

fn serve(stream: TcpStream, slow_paths: HashSet<u64>) -> io::Result<()> {
    let mut stream = BufReader::new(stream);
    //@ One connection stays open for all 1,000 requests, so handshakes do not blur the numbers.
    loop {
        let first = read_head(&mut stream)?;
        let Some(path) = first.split(' ').nth(1) else { return Ok(()) };
        let slow = path[1..].parse().is_ok_and(|n: u64| slow_paths.contains(&n));
        //@ 50 ms on the slow path, 1 ms on the fast one.
        thread::sleep(Duration::from_millis(if slow { 50 } else { 1 }));
        //@ The headers and the body leave in one piece. The text below tells why this matters.
        stream.get_mut().write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")?;
    }
}

fn main() -> io::Result<()> {
    let port: u16 = env::var("SD_HTTP_PORT").ok().and_then(|p| p.parse().ok()).unwrap_or(8601);
    //@ A fixed seed picks the same 15 slow requests on every run. This is 1.5 percent of all requests.
    let (mut seed, mut slow_paths) = (7, HashSet::new());
    while slow_paths.len() < 15 {
        slow_paths.insert(random_below(&mut seed, 1000));
    }
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || -> io::Result<()> { serve(listener.accept()?.0, slow_paths) });

    let mut client = BufReader::new(TcpStream::connect(("127.0.0.1", port))?);
    let mut times = Vec::new();
    for n in 0..1000 {
        //@ Time each request from the client side, which is what a user feels.
        let start = Instant::now();
        client.get_mut().write_all(format!("GET /{n} HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n").as_bytes())?;
        read_head(&mut client)?;
        client.read_exact(&mut [0; 2])?;
        times.push(start.elapsed().as_secs_f64() * 1000.0);
    }

    times.sort_by(f64::total_cmp);
    //@ Nearest rank percentile on the sorted times.
    let pct = |p: f64| times[((p * times.len() as f64 / 100.0).ceil() as usize).max(1) - 1];
    println!("requests {}, mean {:.1} ms", times.len(), times.iter().sum::<f64>() / times.len() as f64);
    for p in [50.0, 90.0, 99.0, 99.9] {
        println!("p{p:<5} {:6.1} ms", pct(p));
    }
    println!("max    {:6.1} ms", pct(100.0));
    println!("slow requests: {}", times.iter().filter(|&&t| t > 25.0).count());
    Ok(())
}
