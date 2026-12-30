//== starter
struct Server {
    name: &'static str,
    lsn: u32,
    lag_ms: u32,
}

enum Event {
    Write(u32),
    Read,
}

fn choose(marker: u32, copies: &[Server], primary: &Server) -> &'static str {
    // your code here
    primary.name
}

fn session(events: &[Event], copies: &[Server], primary: &Server) -> Vec<&'static str> {
    // your code here
    vec![]
}
//== solution
struct Server {
    name: &'static str,
    lsn: u32,
    lag_ms: u32,
}

enum Event {
    Write(u32),
    Read,
}

fn quickest<'a>(marker: u32, copies: &'a [Server], primary: &'a Server) -> &'a Server {
    copies.iter().filter(|c| c.lsn >= marker).min_by_key(|c| c.lag_ms).unwrap_or(primary)
}

fn choose(marker: u32, copies: &[Server], primary: &Server) -> &'static str {
    quickest(marker, copies, primary).name
}

fn session(events: &[Event], copies: &[Server], primary: &Server) -> Vec<&'static str> {
    let mut marker = 0;
    let mut answers = vec![];
    for event in events {
        match event {
            Event::Write(lsn) => marker = marker.max(*lsn),
            Event::Read => {
                let server = quickest(marker, copies, primary);
                marker = marker.max(server.lsn);
                answers.push(server.name);
            }
        }
    }
    answers
}
//== tests
choose(100, &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })
choose(125, &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })
choose(0, &[Server { name: "a", lsn: 90, lag_ms: 5 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })
session(&[Event::Read, Event::Write(110), Event::Read, Event::Write(130), Event::Read], &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })
session(&[Event::Write(100), Event::Read, Event::Read], &[Server { name: "a", lsn: 99, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 9 }, Server { name: "c", lsn: 100, lag_ms: 9 }], &Server { name: "p", lsn: 130, lag_ms: 2 })
