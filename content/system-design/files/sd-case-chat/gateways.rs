// 8.3 Chat and presence
// Program "gateways" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis in it.
// Save the file as src/main.rs and run it with cargo run.

// Finding the phones of a group on a real Redis: a table of sessions, one call for each gateway, and a gateway that dies.
use redis::{Commands, Connection, PubSub, RedisResult};
use std::collections::BTreeMap;
use std::time::Duration;
use std::{env, thread};

const GATES: [&str; 4] = ["g1", "g2", "g3", "g4"];

struct Member {
    user: String,
    gate: &'static str,
    offline: bool,
}

struct Group {
    r: Connection,
    members: Vec<Member>,
    log: Vec<String>, // the log of the chat, stored once
}

impl Group {
    /// The members that fit a condition connect to a gateway: their own, or another one.
    fn connect(&mut self, who: impl Fn(&Member) -> bool, other: Option<&str>) -> RedisResult<usize> {
        let mut count = 0;
        for m in self.members.iter().filter(|m| !m.offline && who(m)) {
            let () = self.r.pset_ex(format!("where:{}", m.user), other.unwrap_or(m.gate), 400)?; // a session is a promise with an end
            count += 1;
        }
        Ok(count)
    }

    fn send(&mut self, text: &str) -> RedisResult<()> {
        self.log.push(text.to_string());
        let keys: Vec<String> = self.members.iter().map(|m| format!("where:{}", m.user)).collect();
        let sessions: Vec<Option<String>> = self.r.mget(&keys)?; // one question for all members
        let mut by_gate = BTreeMap::new();
        for gate in sessions.iter().flatten() {
            *by_gate.entry(gate).or_insert(0) += 1;
        }
        let mut reached = 0;
        for (gate, users) in &by_gate {
            let listeners: u32 = self.r.publish(gate, format!("{}|{text}|{users}", self.log.len()))?;
            // how many gateways listened: 1 or 0
            if listeners > 0 {
                reached += users;
            } else {
                println!("    nobody listens on {gate}: {users} phones wait for their next connection");
            }
        }
        let asleep = sessions.iter().filter(|gate| gate.is_none()).count();
        println!("  no. {}: 1 write, {} calls, {reached} phones reached, {asleep} get a push", self.log.len(), by_gate.len());
        Ok(())
    }
}

fn main() -> RedisResult<()> {
    let client = redis::Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?;
    // 200 members on 4 gateways
    let members = (1..=200).map(|i| Member { user: format!("u{i}"), gate: GATES[i % 4], offline: i % 5 == 0 }).collect();
    let mut group = Group { r: client.get_connection()?, members, log: vec![] };
    let mut connections = GATES.iter().map(|_| client.get_connection()).collect::<RedisResult<Vec<_>>>()?;
    let mut lines: Vec<PubSub> = connections.iter_mut().map(|con| con.as_pubsub()).collect();
    for (line, gate) in lines.iter_mut().zip(GATES) {
        line.subscribe(gate)?;
    }
    group.connect(|_| true, None)?;

    println!("all four gateways are up");
    group.send("Dinner at eight?")?;
    println!("gateway 2 dies, and its sessions are still in the table");
    drop(lines.remove(1));
    thread::sleep(Duration::from_millis(50));
    group.send("Or at nine?")?;
    println!("a moment later the old sessions have ended, and the living gateways have renewed theirs");
    thread::sleep(Duration::from_millis(450));
    group.connect(|m| m.gate != "g2", None)?;
    group.send("Fine, nine.")?;
    println!("the phones of gateway 2 connect to gateway 3 and ask for everything after no. 1");
    let back = group.connect(|m| m.gate == "g2", Some("g3"))?;
    println!("  {back} phones get {:?}", &group.log[1..]);
    group.send("See you!")
}
