//@note HTTP is only text on a socket, so this program reads and writes it by hand. A real service in Rust uses the crates axum and reqwest. The form of the header is checked by hand too, because Rust has no patterns for text in its standard library.
// Three small services on real sockets. Each one passes on the header traceparent and reports its own span.
use std::collections::BTreeSet;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Mutex, PoisonError};
use std::time::{Duration, Instant};
use std::{env, error::Error, mem, thread};

type Res<T> = Result<T, Box<dyn Error>>;

struct Span {
    trace: String,
    id: String,
    parent: Option<String>,
    name: &'static str,
    start: Instant,
    took: Duration,
}

static SPANS: Mutex<Vec<Span>> = Mutex::new(Vec::new()); // stands for the store of the tracing system

#[derive(Clone, Copy)]
struct Service {
    name: &'static str,
    offset: u16,
    work_ms: u64,
    calls: &'static [u16],
}

const PLAN: [Service; 4] = [
    Service { name: "gateway", offset: 0, work_ms: 20, calls: &[1] },
    Service { name: "orders", offset: 1, work_ms: 30, calls: &[2, 3] },
    Service { name: "stock", offset: 2, work_ms: 40, calls: &[] },
    Service { name: "payment", offset: 3, work_ms: 160, calls: &[] },
];

//@ The form of the header, checked piece by piece. Anything else is ignored.
fn read_header(header: &str) -> Option<(String, String, String)> {
    let parts: Vec<&str> = header.split('-').collect();
    let [version, trace, parent, flags] = parts[..] else { return None };
    let hex = |text: &str, length| text.len() == length && text.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'));
    let good = version == "00" && hex(trace, 32) && hex(parent, 16) && hex(flags, 2);
    good.then(|| (trace.to_string(), parent.to_string(), flags.to_string()))
}

fn work(service: Service, port: u16, mut line: TcpStream) -> Res<()> {
    let head: Vec<String> = BufReader::new(&line).lines().map_while(Result::ok).take_while(|l| !l.is_empty()).collect();
    let found = head.iter().find_map(|l| l.strip_prefix("traceparent: ")).and_then(read_header);
    //@ Keep the trace id of the caller, or invent one at the beginning of the journey.
    let (trace, parent, flags) = match found {
        Some((trace, parent, flags)) => (trace, Some(parent), flags),
        None => (format!("{:032x}", rand::random::<u128>()), None, "01".to_string()),
    };
    //@ A new span id for the work of this service.
    let (id, start) = (format!("{:016x}", rand::random::<u64>()), Instant::now());
    thread::sleep(Duration::from_millis(service.work_ms));
    for other in service.calls {
        // one after the other
        //@ Pass it on, with the own span id as the parent of the next one.
        get(port + other, Some(&format!("00-{trace}-{id}-{flags}")))?;
    }
    //@ The report. It is sent when the work is done, so the last service reports first.
    let span = Span { trace, id, parent, name: service.name, start, took: start.elapsed() };
    SPANS.lock().unwrap_or_else(PoisonError::into_inner).push(span);
    line.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")?;
    Ok(())
}

fn get(port: u16, traceparent: Option<&str>) -> Res<()> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    let header = traceparent.map_or(String::new(), |value| format!("traceparent: {value}\r\n"));
    line.write_all(format!("GET / HTTP/1.1\r\nHost: shop\r\n{header}\r\n").as_bytes())?;
    let mut answer = String::new();
    line.read_to_string(&mut answer)?;
    if answer.starts_with("HTTP/1.1 200") { Ok(()) } else { Err("the service failed".into()) }
}

/// Asks the gateway and gives the spans that were reported.
fn ask(port: u16, traceparent: Option<&str>) -> Res<Vec<Span>> {
    get(port, traceparent)?;
    Ok(mem::take(&mut *SPANS.lock().unwrap_or_else(PoisonError::into_inner)))
}

fn tens(time: Duration) -> f64 {
    (time.as_secs_f64() * 100.0).round() * 10.0
}

//@ The tree is built from the field parent alone.
fn show(spans: &[Span], parent: Option<&str>, depth: usize, zero: Instant) {
    for s in spans.iter().filter(|s| s.parent.as_deref() == parent) {
        let name = "  ".repeat(depth) + s.name;
        println!("{name:16} starts at {:3} ms, takes about {:3} ms", tens(s.start - zero), tens(s.took));
        show(spans, Some(&s.id), depth + 1, zero);
    }
}

fn traces(spans: &[Span]) -> BTreeSet<&str> {
    spans.iter().map(|s| s.trace.as_str()).collect()
}

fn main() -> Res<()> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    for service in PLAN {
        let listener = TcpListener::bind(("127.0.0.1", port + service.offset))?;
        thread::spawn(move || {
            for line in listener.incoming().flatten() {
                if let Err(error) = work(service, port, line) {
                    eprintln!("{} failed: {error}", service.name);
                }
            }
        });
    }

    let mut spans = ask(port, None)?;
    println!("spans reported: {:?}", spans.iter().map(|s| s.name).collect::<Vec<_>>());
    println!("different trace ids: {}", traces(&spans).len());
    spans.sort_by_key(|s| s.start);
    show(&spans, None, 0, spans[0].start);

    let spans = ask(port, Some("00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"))?;
    println!("a caller with a trace of its own: {:?}", traces(&spans));
    let spans = ask(port, Some(&format!("00-{}-00f067aa0ba902b7-01", "Z".repeat(32))))?;
    let ids = traces(&spans);
    println!("a broken header: trace id starts anew: {}", ids.len() == 1 && !ids.iter().any(|id| id.contains('Z')));
    Ok(())
}
