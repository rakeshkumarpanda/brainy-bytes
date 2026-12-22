// 2.9 Advanced traits
// Example "asynctrait" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

// async fn and impl Trait in traits (stable since Rust 1.75)
trait Store {
    fn ids(&self) -> impl Iterator<Item = u32>;          // each impl picks its own iterator type
    async fn price(&self, id: u32) -> Option<u32>;
}

struct Menu;

impl Store for Menu {
    fn ids(&self) -> impl Iterator<Item = u32> { [1, 2, 3].into_iter() }
    async fn price(&self, id: u32) -> Option<u32> {
        match id { 1 => Some(20), 2 => Some(35), _ => None }
    }
}

// A tiny executor, enough to run a future that never waits on I/O
fn block_on<F: std::future::Future>(f: F) -> F::Output {
    use std::task::{Context, Poll, Waker};
    let mut f = std::pin::pin!(f);
    let mut cx = Context::from_waker(Waker::noop());
    loop {
        if let Poll::Ready(v) = f.as_mut().poll(&mut cx) { return v; }
    }
}

fn main() {
    let m = Menu;
    for id in m.ids() {
        println!("item {id}: {:?}", block_on(m.price(id)));
    }
}
