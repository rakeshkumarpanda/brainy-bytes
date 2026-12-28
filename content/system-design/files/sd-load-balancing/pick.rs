// 2.1 Load balancers, proxies and gateways
// Program "pick" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 pick.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The same nine requests, spread over three servers in two ways. Two of the requests are slow.
const WORK: [u32; 9] = [900, 50, 50, 900, 50, 50, 50, 50, 50]; // ms each request needs
const GAP: u32 = 60; // a new request arrives every 60 ms

enum Rule {
    RoundRobin,
    LeastConnections,
}

struct Placed {
    server: usize,
    wait: u32,
}

fn spread(rule: Rule) -> Vec<Placed> {
    let mut busy: [Vec<u32>; 3] = Default::default(); // finish times of the open requests of each server
    let mut turn = 0;
    let mut row = Vec::new();
    for (now, ms) in (0..).step_by(GAP as usize).zip(WORK) {
        for open in &mut busy {
            open.retain(|&end| end > now); // finished requests leave
        }
        let s = match rule {
            Rule::RoundRobin => {
                turn += 1;
                (turn - 1) % 3
            }
            // the first server wins a tie
            Rule::LeastConnections => (0..3).min_by_key(|&k| busy[k].len()).unwrap_or(0),
        };
        let start = busy[s].iter().copied().fold(now, u32::max); // each server works on one request at a time
        busy[s].push(start + ms);
        row.push(Placed { server: s + 1, wait: start - now });
    }
    row
}

fn main() {
    for (rule, name) in [(Rule::RoundRobin, "round robin"), (Rule::LeastConnections, "least connections")] {
        let row = spread(rule);
        let servers: String = row.iter().map(|p| format!(" {:4}", p.server)).collect();
        let waits: String = row.iter().map(|p| format!(" {:4}", p.wait)).collect();
        println!("{name}");
        println!("  server :{servers}");
        println!("  wait ms:{waits}");
        println!("  total waiting: {} ms", row.iter().map(|p| p.wait).sum::<u32>());
    }
}
