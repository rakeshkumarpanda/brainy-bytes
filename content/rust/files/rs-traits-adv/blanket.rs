// 2.9 Advanced traits
// Example "blanket" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fmt::Display;

// An extension trait with a blanket impl: every type that is Display gets .boxed()
trait Boxed {
    fn boxed(&self) -> String;
}

impl<T: Display + ?Sized> Boxed for T {
    fn boxed(&self) -> String {
        let text = self.to_string();
        let line = "-".repeat(text.chars().count() + 2);
        format!("+{line}+\n| {text} |\n+{line}+")
    }
}

// Extension methods on a std type you do not own
trait RupeeExt {
    fn rupees(self) -> String;
}

impl RupeeExt for u32 {
    fn rupees(self) -> String {
        let s = self.to_string();
        if s.len() <= 3 { return format!("₹{s}"); }
        let (head, last3) = s.split_at(s.len() - 3);
        let mut groups: Vec<&str> = Vec::new();
        let mut h = head;
        while h.len() > 2 { groups.insert(0, &h[h.len() - 2..]); h = &h[..h.len() - 2]; }
        groups.insert(0, h);
        format!("₹{},{}", groups.join(","), last3)
    }
}

fn main() {
    println!("{}", "Thank you".boxed());
    println!("{}", 42.boxed());
    println!("{}", 3.5.boxed());
    println!("{} {} {}", 999u32.rupees(), 125000u32.rupees(), 12345678u32.rupees());
}
