// 5.2 Idiomatic design patterns
// Example "newtype" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug, Clone, Copy, PartialEq, PartialOrd)]
struct Kg(f64);

#[derive(Debug, Clone, Copy)]
struct Pounds(f64);

impl From<Pounds> for Kg {
    fn from(p: Pounds) -> Kg {
        Kg(p.0 * 0.453_592)
    }
}

fn enough_fuel(have: Kg, need: Kg) -> bool {
    have >= need
}

fn main() {
    let need = Kg(22_300.0);
    let gauge = Pounds(22_300.0);                     // the number looks right, the unit is not
    let have: Kg = gauge.into();                     // the conversion has to be written out
    println!("{gauge:?} is {:.0} kg", have.0);
    println!("enough fuel: {}", enough_fuel(have, need));
}
