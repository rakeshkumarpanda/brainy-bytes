//== starter
fn trip(messages: &[&str]) -> (&'static str, u32) {
    let (mut state, mut refused) = ("asked", 0);
    // your code here
    (state, refused)
}
//== solution
/// The allowed steps. None means that the message is refused.
fn step(state: &str, message: &str) -> Option<&'static str> {
    match (state, message) {
        ("asked", "offer") => Some("offered"),
        ("offered", "accept") => Some("accepted"),
        ("offered", "decline" | "timeout") => Some("asked"),
        ("accepted", "arrive") => Some("waiting"),
        ("waiting", "start") => Some("driving"),
        ("driving", "finish") => Some("finished"),
        ("asked" | "offered" | "accepted" | "waiting", "cancel") => Some("cancelled"),
        _ => None,
    }
}

fn trip(messages: &[&str]) -> (&'static str, u32) {
    let (mut state, mut refused) = ("asked", 0);
    for message in messages {
        match step(state, message) {
            Some(next) => state = next,
            None => refused += 1,
        }
    }
    (state, refused)
}
//== tests
trip(&["offer", "accept", "arrive", "start", "finish"])
trip(&["offer", "cancel", "accept"])
trip(&["offer", "timeout", "accept", "offer", "accept", "accept"])
trip(&["offer", "accept", "arrive", "start", "cancel"])
