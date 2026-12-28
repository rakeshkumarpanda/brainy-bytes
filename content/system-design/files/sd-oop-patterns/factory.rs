// 8.13 Object oriented design and patterns
// Program "factory" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 factory.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Three ways to send a lunch, chosen by a word from the settings file. The checkout knows only cost().
trait Delivery {
    fn cost(&self, km: u32, grams: u32) -> u32;
}

struct Bike;
impl Delivery for Bike {
    fn cost(&self, km: u32, _grams: u32) -> u32 {
        200 + 50 * km
    }
}

struct Van {
    base: u32,
}
impl Delivery for Van {
    fn cost(&self, km: u32, _grams: u32) -> u32 {
        self.base + 10 * km
    }
}

struct Free;
impl Delivery for Free {
    fn cost(&self, _km: u32, _grams: u32) -> u32 {
        0
    }
}

const KNOWN: [&str; 4] = ["bike", "city-van", "free", "van"];

fn make_delivery(name: &str) -> Result<Box<dyn Delivery>, String> {
    Ok(match name {
        "bike" => Box::new(Bike),
        "van" => Box::new(Van { base: 600 }),
        "city-van" => Box::new(Van { base: 450 }),
        "free" => Box::new(Free),
        _ => return Err(format!("unknown delivery '{name}', known are {}", KNOWN.join(", "))),
    })
}

/// A basket holds the price and the grams of each dish.
fn checkout(basket: &[(u32, u32)], delivery: &dyn Delivery, km: u32) -> u32 {
    let price: u32 = basket.iter().map(|(price, _)| price).sum();
    let grams = basket.iter().map(|(_, grams)| grams).sum();
    price + delivery.cost(km, grams)
}

fn main() {
    let basket = [(650, 500), (250, 200)];
    for name in ["bike", "van", "city-van", "free", "drone"] {
        match make_delivery(name) {
            Ok(way) => {
                let parts = [2, 10].map(|km| format!("{km:2} km {:5}", checkout(&basket, way.as_ref(), km)));
                println!("{name:9} {}", parts.join(" "));
            }
            Err(e) => println!("refused: {e}"),
        }
    }
}
