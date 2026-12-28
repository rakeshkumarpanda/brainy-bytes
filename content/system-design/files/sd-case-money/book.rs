// 8.7 Design payments, a wallet and a stock exchange
// Program "book" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 book.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A small stock exchange: best price first, and at the same price whoever came first.
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::collections::binary_heap::PeekMut;

#[derive(Clone, PartialEq, Eq, PartialOrd, Ord)]
struct Offer {
    key: i32,
    number: u32,
    who: String,
    shares: u32,
}

/// Two heaps, the best offer is always on top.
#[derive(Default)]
struct Exchange {
    buys: BinaryHeap<Reverse<Offer>>,
    sells: BinaryHeap<Reverse<Offer>>,
    number: u32,
}

impl Exchange {
    fn order(&mut self, side: &str, who: &str, price: i32, mut shares: u32) {
        self.number += 1; // the place in the line
        let buying = side == "buy";
        let (mine, other) = if buying { (&mut self.buys, &mut self.sells) } else { (&mut self.sells, &mut self.buys) };
        while shares > 0
            && let Some(mut top) = other.peek_mut()
        {
            let best = top.0.key.abs();
            if if buying { price < best } else { price > best } {
                break; // the prices do not meet
            }
            let n = shares.min(top.0.shares);
            println!("   trade: {n} shares at {best} between {who} and {}", top.0.who);
            shares -= n;
            top.0.shares -= n;
            if top.0.shares == 0 {
                PeekMut::pop(top);
            }
        }
        if shares > 0 {
            let key = if buying { -price } else { price };
            mine.push(Reverse(Offer { key, number: self.number, who: who.into(), shares }));
        }
    }
}

fn show(heap: BinaryHeap<Reverse<Offer>>) -> String {
    let mut offers = heap.into_vec();
    offers.sort_by(|a, b| b.cmp(a));
    let parts: Vec<_> = offers.iter().map(|Reverse(o)| format!("({}, {}, {})", o.who, o.key.abs(), o.shares)).collect();
    format!("[{}]", parts.join(", "))
}

fn main() -> Result<(), std::num::ParseIntError> {
    let mut exchange = Exchange::default();
    for line in ["sell Asha 101 50", "sell Bela 100 30", "sell Chen 100 40", "buy Dev 99 20", "buy Esha 101 90", "sell Fay 98 30"] {
        println!("{line}");
        if let [side, who, price, shares] = line.split(' ').collect::<Vec<_>>()[..] {
            exchange.order(side, who, price.parse()?, shares.parse()?);
        }
    }
    println!("left to buy:  {}", show(exchange.buys));
    println!("left to sell: {}", show(exchange.sells));
    Ok(())
}
