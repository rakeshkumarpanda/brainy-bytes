// 2.9 Advanced traits
// Example "gat" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

// A lending iterator needs a generic associated type (GAT, stable since Rust 1.65):
// each item borrows from the iterator itself, so the item type carries a lifetime.
trait LendingIterator {
    type Item<'a> where Self: 'a;
    fn next<'a>(&'a mut self) -> Option<Self::Item<'a>>;
}

// Hands out overlapping windows of a buffer, reusing the same memory
struct Windows { buf: Vec<i32>, size: usize, pos: usize }

impl LendingIterator for Windows {
    type Item<'a> = &'a mut [i32];
    fn next<'a>(&'a mut self) -> Option<Self::Item<'a>> {
        if self.pos + self.size > self.buf.len() { return None; }
        let w = &mut self.buf[self.pos..self.pos + self.size];
        self.pos += 1;
        Some(w)
    }
}

fn main() {
    let mut w = Windows { buf: vec![1, 2, 3, 4, 5], size: 3, pos: 0 };
    while let Some(win) = w.next() {
        win[0] *= 10;                       // we may even change the window
        println!("{:?} sum {}", win, win.iter().sum::<i32>());
    }
    println!("buffer after: {:?}", w.buf);
}
