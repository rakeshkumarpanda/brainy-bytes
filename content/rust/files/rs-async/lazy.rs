// 3.4 Async and await with Tokio
// Example "lazy" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::future::Future;
use std::pin::pin;
use std::task::{Context, Poll, Waker};

async fn make_tea() -> &'static str {
    println!("  (the tea is being made now)");
    "tea is ready"
}

fn main() {
    let fut = make_tea();                       // nothing runs yet
    println!("I have a future, but no tea has been made");
    let mut fut = pin!(fut);                    // a future must stay in one place while polled
    let mut cx = Context::from_waker(Waker::noop());
    match fut.as_mut().poll(&mut cx) {          // this is what an executor does
        Poll::Ready(v) => println!("poll gave Ready: {v}"),
        Poll::Pending => println!("poll gave Pending"),
    }
}
