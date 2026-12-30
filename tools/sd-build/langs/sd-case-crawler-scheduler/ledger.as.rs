//== starter
enum What {
    Take,
    Finish,
}
use What::*;

fn ledger(events: &[(u32, What, &'static str)], lease: u32) -> (Option<&'static str>, u32) {
    // your code here
    (Some("?"), 0)
}

// The tests print Some("B") as B and None as null. You do not have to change this.
fn show((done, loans): (Option<&'static str>, u32)) -> String {
    format!("({}, {loans})", done.unwrap_or("null"))
}
//== solution
enum What {
    Take,
    Finish,
}
use What::*;

fn ledger(events: &[(u32, What, &'static str)], lease: u32) -> (Option<&'static str>, u32) {
    let (mut holder, mut until, mut number) = (None, 0, 0);
    for (second, what, who) in events {
        match what {
            Take if holder.is_none() || *second >= until => {
                holder = Some(*who);
                until = second + lease;
                number += 1;
            }
            Finish if holder == Some(*who) => return (holder, number), // nothing changes after this
            _ => {}
        }
    }
    (None, number)
}

// The tests print Some("B") as B and None as null. You do not have to change this.
fn show((done, loans): (Option<&'static str>, u32)) -> String {
    format!("({}, {loans})", done.unwrap_or("null"))
}
//== tests
show(ledger(&[(0, Take, "A"), (70, Take, "B"), (90, Finish, "B"), (95, Finish, "A")], 60))
show(ledger(&[(0, Take, "A"), (30, Take, "B"), (50, Finish, "A")], 60))
show(ledger(&[(0, Take, "A"), (60, Take, "B"), (61, Finish, "A")], 60))
show(ledger(&[(0, Take, "A"), (80, Finish, "A")], 60))
