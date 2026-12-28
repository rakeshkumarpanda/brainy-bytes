//== starter
#[derive(Default)]
struct Storage {
    // your fields here
}

impl Storage {
    fn write(&mut self, file: &'static str, token: u32, text: &str) -> String {
        // your code here
        "ok".to_string()
    }

    /// Returns the text, or None if there is none.
    fn read(&mut self, file: &'static str, token: u32) -> Option<String> {
        // your code here
        None
    }
}

enum Call {
    Write(&'static str, u32, &'static str), // file, token, text
    Read(&'static str, u32),                // file, token
}
use Call::{Read, Write};

/// The answers as text. The word None stands for a read that found nothing.
fn play(calls: &[Call]) -> Vec<String> {
    let mut s = Storage::default();
    let mut answers = vec![];
    for call in calls {
        answers.push(match *call {
            Write(file, token, text) => s.write(file, token, text),
            Read(file, token) => s.read(file, token).unwrap_or("None".to_string()),
        });
    }
    answers
}
//== solution
use std::collections::HashMap;

#[derive(Default)]
struct Storage {
    text: HashMap<&'static str, String>,
    highest: HashMap<&'static str, u32>,
}

impl Storage {
    fn seen(&mut self, file: &'static str, token: u32) -> bool {
        let highest = self.highest.entry(file).or_default();
        if token < *highest {
            return false;
        }
        *highest = token;
        true
    }

    fn write(&mut self, file: &'static str, token: u32, text: &str) -> String {
        if !self.seen(file, token) {
            return "too old".to_string();
        }
        self.text.insert(file, text.to_string());
        "ok".to_string()
    }

    /// Returns the text, or None if there is none.
    fn read(&mut self, file: &'static str, token: u32) -> Option<String> {
        if self.seen(file, token) { self.text.get(file).cloned() } else { Some("too old".to_string()) }
    }
}

enum Call {
    Write(&'static str, u32, &'static str), // file, token, text
    Read(&'static str, u32),                // file, token
}
use Call::{Read, Write};

/// The answers as text. The word None stands for a read that found nothing.
fn play(calls: &[Call]) -> Vec<String> {
    let mut s = Storage::default();
    let mut answers = vec![];
    for call in calls {
        answers.push(match *call {
            Write(file, token, text) => s.write(file, token, text),
            Read(file, token) => s.read(file, token).unwrap_or("None".to_string()),
        });
    }
    answers
}
//== tests
play(&[Write("a", 33, "x"), Write("a", 34, "y"), Write("a", 33, "z"), Read("a", 34)])
play(&[Write("a", 33, "x"), Read("a", 34), Write("a", 33, "late")])
play(&[Write("a", 34, "x"), Write("b", 33, "y")])
play(&[Write("a", 34, "x"), Write("a", 34, "y"), Read("a", 33)])
play(&[Read("c", 5), Write("c", 4, "x"), Write("c", 5, "y")])
