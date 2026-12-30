// 3.6 Partitioning and sharding
// Program "slots" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis in it.
// Save the file as src/main.rs and run it with cargo run.

// A real Redis Cluster of three servers. We look at the slots, at the redirections, and move one slot while it is in use.
use redis::{Client, Connection, FromRedisValue, RedisResult, cmd};
use std::process::{self, Child, Command, Stdio};
use std::{env, error::Error, fs, thread, time::Duration};

/// Only the part in curly brackets counts, if there is one.
fn slot(key: &str) -> u16 {
    let inside = key.split_once('{').and_then(|(_, rest)| rest.split_once('}')).map(|(part, _)| part);
    let part = inside.filter(|part| !part.is_empty()).unwrap_or(key);
    let mut crc: u16 = 0;
    for byte in part.bytes() {
        crc ^= u16::from(byte) << 8;
        for _ in 0..8 {
            crc = if crc & 0x8000 != 0 { crc << 1 ^ 0x1021 } else { crc << 1 };
        }
    }
    crc % 16384
}

struct Cluster {
    folder: String,
    first: u16,
    servers: Vec<Child>,
    nodes: Vec<Connection>,
}

impl Cluster {
    fn start() -> Result<Cluster, Box<dyn Error>> {
        let first = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
        let folder = env::temp_dir().join(format!("cluster-{}", process::id())).display().to_string();
        let mut cluster = Cluster { folder, first, servers: vec![], nodes: vec![] };
        for port in first..first + 3 {
            let (home, port) = (format!("{}/{port}", cluster.folder), port.to_string());
            fs::create_dir_all(&home)?;
            let mut command = Command::new("redis-server");
            command.args(["--port", &port, "--bind", "127.0.0.1", "--dir", &home, "--save", ""]);
            command.args(["--cluster-enabled", "yes"]);
            cluster.servers.push(command.stdout(Stdio::null()).spawn()?);
            let client = Client::open(format!("redis://127.0.0.1:{port}"))?;
            cluster.nodes.push(loop {
                match client.get_connection() {
                    Ok(node) => break node,
                    Err(_) => thread::sleep(Duration::from_millis(50)), // the server is still starting
                }
            });
        }
        Ok(cluster)
    }

    /// Send a command as it is, without the help of a cluster client.
    fn send<T: FromRedisValue>(&mut self, node: usize, command: &str) -> RedisResult<T> {
        let mut words = command.split(' ');
        cmd(words.next().unwrap_or("")).arg(words.collect::<Vec<_>>()).query(&mut self.nodes[node])
    }

    /// The same, and an error is shown as an answer.
    fn ask(&mut self, node: usize, command: &str) -> String {
        match self.send(node, command) {
            Ok(answer) => answer,
            Err(e) => {
                let text = format!("{} {}", e.code().unwrap_or(""), e.detail().unwrap_or(""));
                (0..3).fold(text, |text, i| text.replace(&format!("127.0.0.1:{}", self.first + i), &format!("server {i}")))
            }
        }
    }
}

/// Runs when the cluster goes out of scope, also after an error.
impl Drop for Cluster {
    fn drop(&mut self) {
        for server in &mut self.servers {
            let _ = server.kill();
            let _ = server.wait();
        }
        let _ = fs::remove_dir_all(&self.folder);
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut c = Cluster::start()?;
    let first = c.first;
    for i in 0..3 {
        let _: () = c.send(i, &format!("CLUSTER ADDSLOTSRANGE {} {}", i * 5462, (i * 5462 + 5461).min(16383)))?;
        let _: () = c.send(i, &format!("CLUSTER SET-CONFIG-EPOCH {}", i + 1))?;
        let _: () = c.send(0, &format!("CLUSTER MEET 127.0.0.1 {}", first + i as u16))?;
    }
    let mut ids: Vec<String> = vec![];
    for i in 0..3 {
        while !c.send::<String>(i, "CLUSTER INFO")?.contains("cluster_state:ok") {
            thread::sleep(Duration::from_millis(100));
        }
        ids.push(c.send(i, "CLUSTER MYID")?);
    }

    let by_redis: u16 = c.send(0, "CLUSTER KEYSLOT basket:42")?;
    println!("slot of basket:42 by hand {} and by Redis {by_redis}", slot("basket:42"));
    let home = usize::from(slot("basket:42") / 5462);
    let wrong = (home + 1) % 3;
    println!("asking server {wrong} -> {}", c.ask(wrong, "SET basket:42 milk"));
    println!("asking server {home} -> {}", c.ask(home, "SET basket:42 milk"));
    let other = usize::from(slot("user:42:name") / 5462);
    println!("two keys at once:    {}", c.ask(other, "MSET user:42:name Asha user:42:city Pune"));
    let same = slot("{user:42}");
    let from = usize::from(same / 5462);
    let to = (from + 1) % 3;
    println!("with a common part:  {} in slot {same}", c.ask(from, "MSET {user:42}:name Asha {user:42}:city Pune"));

    println!("moving slot {same} from server {from} to server {to}");
    let new_port = first + to as u16;
    let _: () = c.send(to, &format!("CLUSTER SETSLOT {same} IMPORTING {}", ids[from]))?;
    let _: () = c.send(from, &format!("CLUSTER SETSLOT {same} MIGRATING {}", ids[to]))?;
    let _: () = c.send(from, &format!("MIGRATE 127.0.0.1 {new_port} {{user:42}}:name 0 1000"))?;
    println!("   city, not moved yet: {}", c.ask(from, "GET {user:42}:city"));
    println!("   name, already gone:  {}", c.ask(from, "GET {user:42}:name"));
    let _: () = c.send(from, &format!("MIGRATE 127.0.0.1 {new_port} {{user:42}}:city 0 1000"))?;
    for i in [to, from] {
        let _: () = c.send(i, &format!("CLUSTER SETSLOT {same} NODE {}", ids[to]))?;
    }
    println!("   after the move:      {}", c.ask(from, "GET {user:42}:name"));
    println!("   the new home says:   {}", c.ask(to, "GET {user:42}:name"));
    Ok(())
}
