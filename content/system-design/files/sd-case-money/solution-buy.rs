// 8.7 Design payments, a wallet and a stock exchange
// Assignment: Eat through the order book. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-buy.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// Each offer is (price, number, shares), and each trade is (number, shares, price).
fn buy(sells: &[(u32, u32, u32)], mut shares: u32, limit: u32) -> Vec<(u32, u32, u32)> {
    let mut sorted = sells.to_vec();
    sorted.sort();
    let mut trades = Vec::new();
    for (price, number, offered) in sorted {
        if price > limit || shares == 0 {
            break;
        }
        let n = shares.min(offered);
        trades.push((number, n, price));
        shares -= n;
    }
    trades
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", buy(&[(102, 1, 5), (101, 2, 3), (101, 3, 4)], 5, 101))) {
        Ok(text) => report(r#"buy(&[(102, 1, 5), (101, 2, 3), (101, 3, 4)], 5, 101)"#, &text, r#"[(2, 3, 101), (3, 2, 101)]"#),
        Err(_) => report(r#"buy(&[(102, 1, 5), (101, 2, 3), (101, 3, 4)], 5, 101)"#, "a panic", r#"[(2, 3, 101), (3, 2, 101)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", buy(&[(103, 1, 4), (101, 2, 3), (102, 3, 5)], 10, 103))) {
        Ok(text) => report(r#"buy(&[(103, 1, 4), (101, 2, 3), (102, 3, 5)], 10, 103)"#, &text, r#"[(2, 3, 101), (3, 5, 102), (1, 2, 103)]"#),
        Err(_) => report(r#"buy(&[(103, 1, 4), (101, 2, 3), (102, 3, 5)], 10, 103)"#, "a panic", r#"[(2, 3, 101), (3, 5, 102), (1, 2, 103)]"#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", buy(&[(105, 1, 5), (104, 2, 2)], 6, 100))) {
        Ok(text) => report(r#"buy(&[(105, 1, 5), (104, 2, 2)], 6, 100)"#, &text, r#"[]"#),
        Err(_) => report(r#"buy(&[(105, 1, 5), (104, 2, 2)], 6, 100)"#, "a panic", r#"[]"#),
    }
}
