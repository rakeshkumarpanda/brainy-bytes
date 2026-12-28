// 1.1 What happens when you open a link
// Program "journey" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 journey.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One request, hop by hop. Change the numbers and see where the time goes.
struct Hop {
    name: &'static str,
    ms: f64,
    network: bool,
}

fn main() {
    let rtt = 40.0; // ms for one round trip between you and the server
    let dns_cached = false; // does the browser already know the address
    let reuse = false; // is a connection to the server already open
    let cache_hit = false; // is the answer already in the cache

    let mut hops = Vec::new();
    if !dns_cached {
        hops.push(Hop { name: "DNS lookup", ms: rtt + 20.0, network: true });
    }
    if !reuse {
        hops.push(Hop { name: "TCP connect", ms: rtt, network: true });
        hops.push(Hop { name: "TLS 1.3 handshake", ms: rtt, network: true });
    }
    hops.push(Hop { name: "request travels out", ms: rtt / 2.0, network: true });
    hops.push(Hop { name: "load balancer and app code", ms: 6.0, network: false });
    hops.push(Hop { name: "cache lookup", ms: 1.0, network: false });
    if !cache_hit {
        hops.push(Hop { name: "database query", ms: 10.0, network: false });
    }
    hops.push(Hop { name: "response travels back", ms: rtt / 2.0, network: true });

    let (mut total, mut network) = (0.0, 0.0);
    for hop in &hops {
        total += hop.ms;
        if hop.network {
            network += hop.ms;
        }
        println!("{:28} {:5.0} ms   running total {total:5.0} ms", hop.name, hop.ms);
    }
    println!("network share {:.0}% of {total:.0} ms", 100.0 * network / total);
}
