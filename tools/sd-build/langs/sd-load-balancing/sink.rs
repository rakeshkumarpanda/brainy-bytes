// Four servers, one of them broken. It answers every request with an error, and it does so very quickly.
#[derive(PartialEq)]
enum Rule {
    RoundRobin,
    LeastConnections,
}

fn simulate(rule: Rule, eject: bool) -> u32 {
    let mut busy: [Vec<u32>; 4] = Default::default(); // finish times of the open requests on each server
    let (mut strikes, mut errors, mut turn) = (0, 0, 0);
    let mut pool = vec![0, 1, 2, 3]; // the servers that get requests
    for i in 0..2000 {
        let now = i * 5; // a request arrives every 5 ms
        for open in &mut busy {
            //@ Finished requests leave, so the vector holds only the open ones.
            open.retain(|&end| end > now);
        }
        let s = if rule == Rule::RoundRobin {
            turn += 1;
            pool[(turn - 1) % pool.len()]
        } else {
            //@ Least connections: the server with the fewest open requests. The first one wins a tie.
            pool.iter().copied().min_by_key(|&k| busy[k].len()).expect("the pool is never empty")
        };
        if s == 3 {
            // the broken one: an error after 2 ms
            //@ The broken server is free again after 2 ms.
            busy[s].push(now + 2);
            errors += 1;
            strikes += 1;
            //@ The balancer counts the errors and takes the server out after five.
            if eject && strikes == 5 {
                pool = vec![0, 1, 2]; // five errors in a row
            }
        } else {
            // a healthy one: a good answer after 100 ms
            //@ A good answer keeps the server busy for 100 ms.
            busy[s].push(now + 100);
        }
    }
    errors
}

fn main() {
    for (name, rule) in [("round robin", Rule::RoundRobin), ("least connections", Rule::LeastConnections)] {
        let share = simulate(rule, false) as f64 / 2000.0 * 100.0;
        println!("{name:18} {share:3.0}% of the users get an error");
    }
    let errors = simulate(Rule::LeastConnections, true);
    println!("least connections, server removed after 5 errors: {errors} errors in total");
}
