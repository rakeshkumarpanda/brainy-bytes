// 6.6 Anatomy of a production service
// Program "layers" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 layers.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One order through three layers. Each layer has its own words for what goes wrong.
enum Trouble {
    SoldOut { wanted: u32, left: u32 },
    StorageDown,
}

// knows how tickets are stored
struct Repository {
    left: u32,
    broken: bool,
}

impl Repository {
    fn tickets_left(&self) -> Result<u32, Trouble> {
        if self.broken { Err(Trouble::StorageDown) } else { Ok(self.left) }
    }

    fn save_order(&mut self, quantity: u32) {
        self.left -= quantity;
    }
}

// knows the rules of the business
struct TicketService {
    repo: Repository,
}

impl TicketService {
    fn order(&mut self, wanted: u32) -> Result<u32, Trouble> {
        let left = self.repo.tickets_left()?;
        if wanted > left {
            return Err(Trouble::SoldOut { wanted, left });
        }
        self.repo.save_order(wanted);
        Ok(left - wanted)
    }
}

// knows HTTP, and nothing else
fn handler(service: &mut TicketService, quantity: Option<&str>) -> (u16, String) {
    let Some(quantity) = quantity.and_then(|text| text.parse().ok()) else {
        return (400, "quantity is missing or not a number".into());
    };
    match service.order(quantity) {
        Ok(left) => (201, format!("order accepted, {left} left")),
        Err(Trouble::SoldOut { wanted, left }) => (409, format!("not enough tickets: wanted {wanted}, left {left}")),
        Err(Trouble::StorageDown) => (503, "please try again later".into()),
    }
}

fn main() {
    let mut service = TicketService { repo: Repository { left: 3, broken: false } };
    for quantity in [Some("2"), Some("2"), None, Some("1")] {
        let form = quantity.map_or("{}".into(), |quantity| format!("{{quantity: {quantity}}}"));
        let (status, text) = handler(&mut service, quantity);
        println!("{form} -> {status} {text}");
    }
    let mut service = TicketService { repo: Repository { left: 3, broken: true } };
    let (status, text) = handler(&mut service, Some("1"));
    println!("database down -> {status} {text}");
}
