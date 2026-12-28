use std::collections::BTreeSet;

//@ Three states, and the compiler knows that there are no others.
#[derive(Clone, Copy, PartialEq)]
enum State {
    Idle,
    Up,
    Down,
}

/// What the lift did in one step.
#[derive(PartialEq)]
enum Did {
    Open,
    Move,
    Nothing,
}

/// One lift. Each step takes one time unit: it moves one floor, or opens the door, or stands still.
struct Lift {
    floor: u32,
    top: u32,
    state: State,
    //@ A set: pressing a button five times is one call. A BTreeSet also keeps the floors in order.
    calls: BTreeSet<u32>,
}

impl Lift {
    fn new(floor: u32, top: u32) -> Self {
        Lift { floor, top, state: State::Idle, calls: BTreeSet::new() }
    }

    fn call(&mut self, floor: u32) -> bool {
        if floor > self.top {
            return false;
        }
        self.calls.insert(floor);
        true
    }

    fn choose(&self) -> State {
        let above = self.calls.range(self.floor + 1..).next();
        let below = self.calls.range(..self.floor).next_back();
        //@ The table from above. The present direction wins while somebody waits there.
        match (above, below) {
            (None, None) => State::Idle,
            (Some(_), None) => State::Up,
            (None, Some(_)) => State::Down,
            (Some(_), Some(_)) if self.state != State::Idle => self.state,
            (Some(up), Some(down)) if up - self.floor < self.floor - down => State::Up,
            _ => State::Down,
        }
    }

    fn step(&mut self) -> Did {
        //@ remove returns true if the floor was in the set, so it asks and removes at once.
        let open = self.calls.remove(&self.floor);
        self.state = self.choose();
        if open {
            return Did::Open; // the door is a step of its own, so the lift cannot move with an open door
        }
        match self.state {
            State::Up => self.floor += 1,
            State::Down => self.floor -= 1,
            State::Idle => return Did::Nothing,
        }
        Did::Move
    }
}

fn main() {
    let mut lift = Lift::new(3, 9);
    for floor in [5, 2, 8, 1] {
        lift.call(floor);
    }
    println!("floor 12: {}", if lift.call(12) { "yes" } else { "no" });
    let (mut log, mut moved) = (vec![], 0);
    for t in 0..40 {
        if t == 4 {
            lift.call(6); // somebody presses while the lift is moving
        }
        match lift.step() {
            Did::Nothing => break,
            Did::Open => log.push(format!("{}@{t}", lift.floor)),
            Did::Move => moved += 1,
        }
    }
    let state = match lift.state {
        State::Idle => "idle",
        State::Up => "up",
        State::Down => "down",
    };
    println!("stops: {}", log.join(" "));
    println!("floors moved: {moved} and now {state}");
}
