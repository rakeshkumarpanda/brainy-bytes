//== starter
#[derive(Default)]
struct State {
    started: bool,
    stuck: bool,
    database: bool,
    leaving: bool,
}

fn probe(kind: &str, state: State) -> u16 {
    // your code here
    0
}
//== solution
#[derive(Default)]
struct State {
    started: bool,
    stuck: bool,
    database: bool,
    leaving: bool,
}

fn probe(kind: &str, state: State) -> u16 {
    let ok = match kind {
        "live" => !state.stuck,
        _ => state.started && !state.stuck && !state.leaving,
    };
    if ok { 200 } else { 503 }
}
//== tests
probe("live", State { started: true, ..State::default() })
probe("live", State { started: true, stuck: true, database: true, ..State::default() })
probe("ready", State { database: true, ..State::default() })
probe("ready", State { started: true, ..State::default() })
probe("ready", State { started: true, database: true, leaving: true, ..State::default() })
