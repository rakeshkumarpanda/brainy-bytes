// 2.1 Load balancers, proxies and gateways
// Program "maglev" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 maglev.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The Maglev lookup table, with the small example of the paper: 3 backends, 7 slots.
use std::fmt::Display;

const M: usize = 7;

struct Backend {
    name: &'static str,
    offset: usize,
    skip: usize,
}

impl Backend {
    fn slot(&self, wish: usize) -> usize {
        (self.offset + wish * self.skip) % M
    }
}

fn build(backends: &[&Backend]) -> [&'static str; M] {
    let mut table = [""; M]; // an empty text means that the slot is free
    let mut next = vec![0; backends.len()]; // how far each backend is in its wish list
    let mut filled = 0;
    loop {
        for (b, wish) in backends.iter().zip(&mut next) {
            // they take turns
            while !table[b.slot(*wish)].is_empty() {
                *wish += 1; // already taken, go to the next wish
            }
            table[b.slot(*wish)] = b.name;
            *wish += 1;
            filled += 1;
            if filled == M {
                return table;
            }
        }
    }
}

fn show(title: &str, cells: &[impl Display]) {
    let line: String = cells.iter().map(|c| format!(" {c:>3}")).collect();
    println!("{title}{line}");
}

fn main() {
    let b0 = Backend { name: "B0", offset: 3, skip: 4 };
    let b1 = Backend { name: "B1", offset: 0, skip: 2 };
    let b2 = Backend { name: "B2", offset: 3, skip: 1 };
    for b in [&b0, &b1, &b2] {
        let wishes: Vec<usize> = (0..M).map(|j| b.slot(j)).collect();
        println!("{} wants the slots {wishes:?}", b.name);
    }
    let full = build(&[&b0, &b1, &b2]);
    let less = build(&[&b0, &b2]);
    let slots: Vec<usize> = (0..M).collect();
    show("slot        ", &slots);
    show("all three   ", &full);
    show("without B1  ", &less);
    let changed = full.iter().zip(&less).filter(|(a, b)| a != b && **a != "B1").count();
    println!("changed although B1 was not there: {changed}");
}
