//@note The dictionary of the Python version is a struct with public fields. Rust shows with &mut which function may change the card, but it does not check whether the change makes sense.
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
