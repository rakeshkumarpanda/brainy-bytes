// 8.16 Mock interviews and the final exam
// Program "library" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 library.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The core of the library task: copies, loans and a fair line of waiting readers.
use std::collections::{HashMap, VecDeque};

#[derive(Default)]
struct Title {
    free: usize,                 // copies on the shelf
    loans: HashMap<String, u32>, // reader -> last day
    line: VecDeque<String>,      // readers who wait
    kept: VecDeque<(String, u32)>, // reader and last day to fetch the copy that was laid aside
}

impl Title {
    /// To the next in line, or to the shelf.
    fn pass_on(&mut self, until: u32) {
        match self.line.pop_front() {
            Some(who) => self.kept.push_back((who, until)),
            None => self.free += 1,
        }
    }

    /// Laid aside and not fetched in time. The oldest stand in front.
    fn expire(&mut self, today: u32, hold: u32) {
        while self.kept.pop_front_if(|(_, last)| *last < today).is_some() {
            self.pass_on(today + hold);
        }
    }
}

struct Library {
    titles: HashMap<&'static str, Title>,
    days: u32,
    hold: u32,
}

impl Library {
    fn borrow(&mut self, who: &str, title: &str, today: u32) -> String {
        let Some(t) = self.titles.get_mut(title) else {
            return "no".to_string();
        };
        t.expire(today, self.hold);
        if t.loans.contains_key(who) {
            return "no".to_string();
        }
        if let Some(i) = t.kept.iter().position(|(reader, _)| reader == who) {
            t.kept.remove(i); // a copy was laid aside for this reader
        } else if t.free > 0 {
            t.free -= 1;
        } else {
            let place = t.line.iter().position(|reader| reader == who).unwrap_or_else(|| {
                t.line.push_back(who.to_string());
                t.line.len() - 1
            });
            return format!("place {} in line", place + 1);
        }
        t.loans.insert(who.to_string(), today + self.days);
        format!("until day {}", today + self.days)
    }

    fn give_back(&mut self, who: &str, title: &str, today: u32) -> String {
        let Some(t) = self.titles.get_mut(title) else {
            return "no".to_string();
        };
        if t.loans.remove(who).is_none() {
            return "no".to_string();
        }
        t.pass_on(today + self.hold);
        "thanks".to_string()
    }

    /// Always true: this number never changes.
    fn copies(&self, title: &str) -> usize {
        self.titles.get(title).map_or(0, |t| t.free + t.loans.len() + t.kept.len())
    }
}

fn main() {
    let momo = Title { free: 1, ..Default::default() };
    let mut lib = Library { titles: HashMap::from([("Momo", momo)]), days: 14, hold: 3 };
    let steps = [
        ("borrow", "Ada", 1),
        ("borrow", "Ben", 2),
        ("borrow", "Cem", 3),
        ("give_back", "Ada", 9),
        ("borrow", "Dia", 10),
        ("borrow", "Cem", 13),
        ("give_back", "Ben", 14),
        ("borrow", "Ben", 14),
    ];
    for (act, who, day) in steps {
        let answer = if act == "borrow" { lib.borrow(who, "Momo", day) } else { lib.give_back(who, "Momo", day) };
        println!("day {day:2} {who} {act:9} {answer:16} copies {}", lib.copies("Momo"));
    }
}
