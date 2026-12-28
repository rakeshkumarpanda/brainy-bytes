// A model of a log broker in plain Rust. It is not Kafka, but the rules are the same.
use std::collections::HashMap;

#[derive(Default)]
struct Log {
    events: Vec<String>,
    first: usize,                          // the offset of the oldest event that is still kept
    places: HashMap<&'static str, usize>,  // reader -> next offset
}

impl Log {
    fn write(&mut self, event: String) -> usize {
        self.events.push(event);
        self.first + self.events.len() - 1
    }

    fn read(&mut self, reader: &'static str) -> (usize, Vec<String>) {
        const MOST: usize = 3;
        let place = self.places.get(reader).copied().unwrap_or(0).max(self.first);
        let batch: Vec<String> = self.events.iter().skip(place - self.first).take(MOST).cloned().collect();
        //@ Reading changes only the place of the reader. The events stay where they are.
        self.places.insert(reader, place + batch.len());
        (place, batch)
    }

    fn keep_only(&mut self, count: usize) {
        let gone = self.events.len().saturating_sub(count);
        self.events.drain(..gone);
        self.first += gone;
    }
}

fn main() {
    let mut log = Log::default();
    for n in 1..8 {
        log.write(format!("order {n}"));
    }
    println!("invoices   {:?}", log.read("invoices"));
    println!("invoices   {:?}", log.read("invoices"));
    println!("statistics {:?}", log.read("statistics"));
    log.keep_only(4);
    println!("after the clean-up the log starts at offset {}", log.first);
    println!("invoices   {:?}", log.read("invoices"));
    println!("newcomer   {:?}", log.read("newcomer"));
    println!("written at {}", log.write("order 8".to_string()));
}
