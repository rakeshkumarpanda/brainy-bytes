// 3.1 Smart pointers: Box, Rc and RefCell
// Example "refcell" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::cell::RefCell;

pub trait Messenger {
    fn send(&self, msg: &str);           // takes &self, not &mut self
}

struct MockMessenger {
    sent_messages: RefCell<Vec<String>>,
}

impl Messenger for MockMessenger {
    fn send(&self, message: &str) {
        self.sent_messages.borrow_mut().push(String::from(message));
    }
}

fn set_value(m: &impl Messenger, value: usize, max: usize) {
    let percentage_of_max = value as f64 / max as f64;
    if percentage_of_max >= 1.0 {
        m.send("Error: You are over your quota!");
    } else if percentage_of_max >= 0.9 {
        m.send("Urgent warning: You've used up over 90% of your quota!");
    } else if percentage_of_max >= 0.75 {
        m.send("Warning: You've used up over 75% of your quota!");
    }
}

fn main() {
    let mock = MockMessenger { sent_messages: RefCell::new(vec![]) };
    set_value(&mock, 80, 100);
    set_value(&mock, 95, 100);
    println!("{:?}", mock.sent_messages.borrow());
}
