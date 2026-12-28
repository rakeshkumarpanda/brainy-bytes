//== starter
enum Event {
    Ask(&'static str, u32),  // id, largest cost
    Done(&'static str, u32), // id, real cost
}

fn budget(limit: u32, events: &[Event]) -> (Vec<&'static str>, u32, u32) {
    // your code here. The result is (passed, used, lent)
    (vec![], 0, 1)
}
//== solution
use std::collections::HashMap;

enum Event {
    Ask(&'static str, u32),  // id, largest cost
    Done(&'static str, u32), // id, real cost
}

fn budget(limit: u32, events: &[Event]) -> (Vec<&'static str>, u32, u32) {
    let mut loans = HashMap::new();
    let (mut passed, mut used, mut lent) = (vec![], 0, 0);
    for event in events {
        match event {
            Event::Ask(id, largest) => {
                if used + lent + largest <= limit {
                    loans.insert(*id, *largest);
                    lent += largest;
                    passed.push(*id);
                }
            }
            Event::Done(id, real) => {
                if let Some(loan) = loans.remove(id) {
                    lent -= loan;
                    used += real;
                }
            }
        }
    }
    (passed, used, lent)
}
//== tests
budget(100, &[Event::Ask("a", 60), Event::Ask("b", 60), Event::Done("a", 30), Event::Ask("c", 60)])
budget(100, &[Event::Ask("a", 100), Event::Done("a", 10), Event::Done("a", 10)])
budget(50, &[Event::Ask("a", 51), Event::Done("a", 40)])
budget(10, &[])
