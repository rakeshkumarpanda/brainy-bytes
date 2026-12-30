use std::collections::HashMap;

#[derive(Clone, Copy)]
enum Kind {
    Bike,
    Car,
    Van,
}

impl Kind {
    //@ The compiler complains when a kind is added and forgotten here.
    /// The smallest spot size that fits.
    fn need(self) -> u32 {
        match self {
            Kind::Bike => 1,
            Kind::Car => 2,
            Kind::Van => 3,
        }
    }
}

struct Spot {
    name: &'static str,
    size: u32,
}

struct Ticket {
    spot: Spot,
    since: u32, // minutes
}

trait Fee {
    fn cents(&self, minutes: u32) -> u32;
}

/// First started hour 300 cents, each further one 200, at most 2000 for a day of 24 hours.
struct HourlyFee;
impl Fee for HourlyFee {
    fn cents(&self, minutes: u32) -> u32 {
        let m = minutes.max(1);
        //@ div_ceil rounds up, so 61 minutes are 2 started hours.
        let (days, hours) = (m / 1440, (m % 1440).div_ceil(60));
        let today = if hours == 0 { 0 } else { (300 + 200 * (hours - 1)).min(2000) };
        days * 2000 + today
    }
}

struct ParkingLot<F> {
    free: Vec<Spot>,                  // small ones first
    tickets: HashMap<String, Ticket>, // plate to ticket
    fee: F,
}

impl<F: Fee> ParkingLot<F> {
    fn new(mut spots: Vec<Spot>, fee: F) -> Self {
        spots.sort_by_key(|s| s.size);
        ParkingLot { free: spots, tickets: HashMap::new(), fee }
    }

    //@ Option says in the type that the answer may be no.
    fn enter(&mut self, plate: &str, kind: Kind, now: u32) -> Option<&Ticket> {
        if self.tickets.contains_key(plate) {
            return None;
        }
        //@ The first spot that fits is the smallest one, because the list is sorted. The question mark returns None when there is none.
        let i = self.free.iter().position(|s| s.size >= kind.need())?;
        //@ The spot itself moves from the board into the ticket. Rust does not allow it to be in both places.
        let ticket = Ticket { spot: self.free.remove(i), since: now };
        Some(self.tickets.entry(plate.to_string()).insert_entry(ticket).into_mut())
    }

    fn leave(&mut self, plate: &str, now: u32) -> Option<u32> {
        //@ remove gives None for an unknown plate, so leaving twice does no harm.
        let ticket = self.tickets.remove(plate)?;
        self.free.push(ticket.spot);
        self.free.sort_by_key(|s| s.size);
        Some(self.fee.cents(now - ticket.since))
    }
}

fn show(ticket: Option<&Ticket>) -> String {
    ticket.map_or("no".to_string(), |t| format!("spot {}", t.spot.name))
}

fn main() {
    let spots = [("L1", 3), ("M1", 2), ("S1", 1), ("M2", 2)].map(|(name, size)| Spot { name, size });
    let mut lot = ParkingLot::new(Vec::from(spots), HourlyFee);
    println!("B7 bike: {}", show(lot.enter("B7", Kind::Bike, 0)));
    println!("C1 car: {}", show(lot.enter("C1", Kind::Car, 5)));
    println!("C2 car: {}", show(lot.enter("C2", Kind::Car, 10)));
    println!("C3 car: {}", show(lot.enter("C3", Kind::Car, 20)));
    println!("V9 van: {}", show(lot.enter("V9", Kind::Van, 30)));
    println!("C1 car: {}", show(lot.enter("C1", Kind::Car, 31)));
    println!("C3 pays {}", lot.leave("C3", 115).unwrap_or(0));
    println!("C3 again: {}", if lot.leave("C3", 116).is_none() { "no" } else { "yes" });
    println!("V9 van: {}", show(lot.enter("V9", Kind::Van, 120)));
    println!("V9 pays {}", lot.leave("V9", 120 + 1440 + 61).unwrap_or(0));
}
