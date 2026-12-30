// 4.1 The trouble with distributed systems
// Program "generals" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 generals.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two generals talk through messengers who may be caught. Can any fixed number of letters make both sure?
#[derive(Default)]
struct Got {
    a: u32, // how many letters each general has received
    b: u32,
}

/// Letter 1 goes from A to B, letter 2 back, and so on. The first caught letter ends the exchange.
fn play(letters: u32, caught: u32) -> Got {
    let mut got = Got::default();
    for n in 1..=letters {
        if n == caught {
            break;
        }
        if n % 2 == 1 { got.b += 1 } else { got.a += 1 }
    }
    got
}

/// The rule: attack if you have received every letter that you were waiting for.
fn attacks(letters: u32, got: &Got) -> (bool, bool) {
    (got.a == letters / 2, got.b == letters.div_ceil(2))
}

fn main() {
    for letters in [1, 2, 3, 4, 7] {
        let mut bad = Vec::new();
        for caught in 1..=letters {
            let (a, b) = attacks(letters, &play(letters, caught));
            if a != b {
                let alone = if a { "A" } else { "B" };
                bad.push(format!("letter {caught} caught: {alone} attacks alone"));
            }
        }
        println!("{letters} letters -> {}", bad.join(", "));
    }
}
