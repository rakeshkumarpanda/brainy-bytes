// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "places" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 places.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One request passes a gateway and a service. Which check catches which mistake?
struct Order {
    owner: &'static str,
    sum: u32,
}

fn order(number: u32) -> Option<Order> {
    match number {
        1 => Some(Order { owner: "asha", sum: 40 }),
        2 => Some(Order { owner: "ben", sum: 900 }),
        _ => None,
    }
}

fn user(session: &str) -> Option<&'static str> {
    match session {
        "s-asha" => Some("asha"),
        "s-ben" => Some("ben"),
        _ => None,
    }
}

fn service(user: &str, _method: &str, number: u32, checks_owner: bool) -> String {
    match order(number) {
        Some(order) if !checks_owner || order.owner == user => format!("200 sum {}", order.sum),
        _ => "404".into(), // the same answer for foreign and for missing orders
    }
}

fn gateway(session: &str, method: &str, number: u32, checks_owner: bool) -> String {
    let Some(user) = user(session) else { return "401".into() }; // we do not know you
    if method == "DELETE" {
        return "403".into(); // we know you, and customers may not do this
    }
    service(user, method, number, checks_owner)
}

fn main() {
    for (text, session, method, number) in [
        ("no login", "", "GET", 1),
        ("asha deletes", "s-asha", "DELETE", 1),
        ("asha, her own", "s-asha", "GET", 1),
        ("asha, the order of ben", "s-asha", "GET", 2),
        ("asha, no such order", "s-asha", "GET", 9),
    ] {
        let careless = gateway(session, method, number, false);
        let careful = gateway(session, method, number, true);
        println!("{text:23} gateway only: {careless:12} with the owner check: {careful}");
    }
    println!("somebody inside calls the service directly: {} | {}", service("nobody", "GET", 2, false), service("nobody", "GET", 2, true));
}
