// 7.7 Compute, autoscaling and cost
// Program "unit" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 unit.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// From a pile of bills to one number that means something: the cost of one order.
fn main() {
    let bill = [
        (Some("orders"), "server", 5200.0),
        (Some("orders"), "database", 3900.0),
        (Some("search"), "server", 2600.0),
        (Some("photos"), "traffic", 3100.0),
        (Some("shared"), "network", 1500.0),
        (None, "server", 1700.0),
    ]; // team tag, kind, dollars in this month
    let total: f64 = bill.iter().map(|(_, _, dollars)| dollars).sum();
    for (month, dollars, orders) in [("May", 16_000.0, 400_000.0), ("June", total, 520_000.0)] {
        println!("{month}: {dollars} dollars, {orders} orders, {:.2} cents per order", 100.0 * dollars / orders);
    }

    let direct = |wanted: Option<&str>| -> f64 {
        bill.iter().filter(|(team, _, _)| *team == wanted).map(|(_, _, dollars)| dollars).sum()
    };
    let (unknown, shared) = (direct(None), direct(Some("shared")));
    println!("without a tag: {:.0}% of the bill", 100.0 * unknown / total);
    let base = total - unknown - shared;
    for team in ["orders", "search", "photos"] {
        let dollars = direct(Some(team));
        let part = shared * dollars / base; // shared costs follow the direct ones
        println!("{team}: {dollars} + {part:.0} shared = {:.0}", dollars + part);
    }
}
