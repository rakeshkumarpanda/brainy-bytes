// 3.5 Replication
// Assignment: A reader that never goes back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-marker.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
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

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", choose(100, &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 }))) {
        Ok(text) => report(r#"choose(100, &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, &text, r#""b""#),
        Err(_) => report(r#"choose(100, &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, "a panic", r#""b""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", choose(125, &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 }))) {
        Ok(text) => report(r#"choose(125, &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, &text, r#""p""#),
        Err(_) => report(r#"choose(125, &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, "a panic", r#""p""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", choose(0, &[Server { name: "a", lsn: 90, lag_ms: 5 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 }))) {
        Ok(text) => report(r#"choose(0, &[Server { name: "a", lsn: 90, lag_ms: 5 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, &text, r#""a""#),
        Err(_) => report(r#"choose(0, &[Server { name: "a", lsn: 90, lag_ms: 5 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, "a panic", r#""a""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", session(&[Event::Read, Event::Write(110), Event::Read, Event::Write(130), Event::Read], &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 }))) {
        Ok(text) => report(r#"session(&[Event::Read, Event::Write(110), Event::Read, Event::Write(130), Event::Read], &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, &text, r#"["a", "b", "p"]"#),
        Err(_) => report(r#"session(&[Event::Read, Event::Write(110), Event::Read, Event::Write(130), Event::Read], &[Server { name: "a", lsn: 90, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 5 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, "a panic", r#"["a", "b", "p"]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", session(&[Event::Write(100), Event::Read, Event::Read], &[Server { name: "a", lsn: 99, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 9 }, Server { name: "c", lsn: 100, lag_ms: 9 }], &Server { name: "p", lsn: 130, lag_ms: 2 }))) {
        Ok(text) => report(r#"session(&[Event::Write(100), Event::Read, Event::Read], &[Server { name: "a", lsn: 99, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 9 }, Server { name: "c", lsn: 100, lag_ms: 9 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, &text, r#"["b", "b"]"#),
        Err(_) => report(r#"session(&[Event::Write(100), Event::Read, Event::Read], &[Server { name: "a", lsn: 99, lag_ms: 1 }, Server { name: "b", lsn: 120, lag_ms: 9 }, Server { name: "c", lsn: 100, lag_ms: 9 }], &Server { name: "p", lsn: 130, lag_ms: 2 })"#, "a panic", r#"["b", "b"]"#),
    }
}
