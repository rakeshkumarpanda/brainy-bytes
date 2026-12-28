// 8.13 Object oriented design and patterns
// Program "loose" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 loose.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A lunch card as open data. Three places in the program change it, and each one looks right on its own.
#[allow(dead_code)] // the kiosk and the owner wait for their turn
struct Card {
    owner: String,
    cents: i32,
}

// file canteen.rs
fn canteen(card: &mut Card) {
    if card.cents > 0 {
        card.cents -= 650;
    }
}

// file kiosk.rs
#[allow(dead_code)]
fn kiosk(card: &mut Card) {
    if card.cents >= 250 {
        card.cents -= 250;
    }
}

// file office.rs
fn correction(card: &mut Card, cents: i32) {
    card.cents += cents;
}

fn main() {
    let mut card = Card { owner: "Mira".to_string(), cents: 1200 };
    canteen(&mut card);
    println!("after lunch:        {}", card.cents);
    canteen(&mut card);
    println!("after second lunch: {}", card.cents);
    correction(&mut card, -900); // meant as plus 900
    println!("after correction:   {}", card.cents);
}
