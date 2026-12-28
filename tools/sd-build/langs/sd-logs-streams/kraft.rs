//@note The type Family is the helper from the program before this one, copied into this file.
// Three servers that are brokers and controllers at once. The active controller dies, then a second one.
use std::collections::HashMap;
use std::fs::{self, File};
use std::process::{self, Child, Command};
use std::time::{Duration, Instant};
use std::{env, error::Error, thread};

use rdkafka::ClientConfig;
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::config::RDKafkaLogLevel;
use rdkafka::error::RDKafkaErrorCode;

type Res<T> = Result<T, Box<dyn Error>>;

struct Family {
    dir: String,
    address: String,
    running: HashMap<i32, Child>,
}

impl Family {
    //@ A server can be a broker, a controller or both.
    /// roles: [(1, "controller"), (2, "broker"), (3, "broker,controller")]
    fn new(roles: &[(i32, &str)]) -> Res<Family> {
        let ports = env::var("SD_KAFKA_PORTS").unwrap_or("9192 9193 9194 9195 9196 9197".to_string());
        let ports: Vec<&str> = ports.split(' ').collect();
        let cports = if roles.len() < 4 { &ports[3..] } else { &ports[..] };
        let join = |parts: Vec<String>| parts.join(",");
        let having = |word| roles.iter().enumerate().filter(move |(_, (_, role))| role.contains(word));
        let address = join(having("broker").map(|(i, _)| format!("127.0.0.1:{}", ports[i])).collect());
        //@ The servers that decide together who leads.
        let voters = join(having("controller").map(|(i, (n, _))| format!("{n}@127.0.0.1:{}", cports[i])).collect());
        let dir = env::temp_dir().join(format!("kafka-family-{}", process::id())).to_string_lossy().to_string();
        fs::create_dir(&dir)?;
        let mut family = Family { dir: dir.clone(), address, running: HashMap::new() };
        for (i, (n, role)) in roles.iter().enumerate() {
            let mut listeners = vec![];
            if role.contains("broker") {
                listeners.push(format!("PLAINTEXT://127.0.0.1:{}", ports[i]));
            }
            if role.contains("controller") {
                listeners.push(format!("CONTROLLER://127.0.0.1:{}", cports[i]));
            }
            let listeners = join(listeners);
            //@ The last setting means that we want crashes, no polite goodbyes.
            let settings = format!(
                "process.roles={role}\nnode.id={n}\ncontroller.quorum.voters={voters}\n\
                 listeners={listeners}\ncontroller.listener.names=CONTROLLER\n\
                 log.dirs={dir}/data-{n}\ncontrolled.shutdown.enable=false\n"
            );
            fs::write(family.conf(*n), settings)?;
            //@ Each server gets an empty data folder with the same cluster id.
            family.tool("kafka-storage.sh", &["format", "-t", "c3lzdGVtZGVzaWduMTIzNA", "-c", &family.conf(*n)])?;
        }
        for (n, _) in roles {
            family.start(*n)?;
        }
        for (n, _) in roles {
            family.ready(*n)?;
        }
        Ok(family)
    }

    fn conf(&self, n: i32) -> String {
        format!("{}/server-{n}.properties", self.dir)
    }

    fn script(name: &str, logs: &str) -> Res<Command> {
        let home = env::var("SD_KAFKA_HOME").or(env::var("HOME").map(|h| h + "/kafka"))?;
        let mut command = Command::new(format!("{home}/bin/{name}"));
        command.env("KAFKA_HEAP_OPTS", "-Xmx384m -Xms128m").env("LOG_DIR", logs);
        Ok(command)
    }

    fn tool(&self, name: &str, args: &[&str]) -> Res<String> {
        let out = Family::script(name, &self.dir)?.args(args).output()?;
        let text = String::from_utf8_lossy(&out.stdout).to_string();
        if out.status.success() { Ok(text) } else { Err(text.into()) }
    }

    fn start(&mut self, n: i32) -> Res<()> {
        let out = File::create(format!("{}/out-{n}.log", self.dir))?;
        let mut command = Family::script("kafka-server-start.sh", &format!("{}/logs-{n}", self.dir))?;
        let child = command.arg(self.conf(n)).stdout(out.try_clone()?).stderr(out).spawn()?;
        self.running.insert(n, child);
        Ok(())
    }

    fn ready(&self, n: i32) -> Res<()> {
        while !fs::read_to_string(format!("{}/out-{n}.log", self.dir))?.contains("Kafka Server started") {
            thread::sleep(Duration::from_millis(200));
        }
        Ok(())
    }

    fn kill(&mut self, n: i32) -> Res<()> {
        if let Some(mut server) = self.running.remove(&n) {
            //@ The process is ended from outside and cannot tidy up.
            server.kill()?; // like pulling the plug
            server.wait()?;
        }
        Ok(())
    }
}

impl Drop for Family {
    fn drop(&mut self) {
        for n in self.running.keys().copied().collect::<Vec<_>>() {
            let _ = self.kill(n);
        }
        let _ = fs::remove_dir_all(&self.dir);
    }
}

/// Finds the number behind a name in the text of the tool.
fn number(text: &str, name: &str) -> Option<i32> {
    text.lines().find_map(|line| line.strip_prefix(name)?.strip_prefix(':')?.trim().parse().ok())
}

fn quorum(family: &Family) -> (i32, i32) {
    loop {
        //@ This tool of Kafka shows who leads the controllers.
        let answer = family.tool("kafka-metadata-quorum.sh", &["--bootstrap-server", &family.address, "describe", "--status"]);
        if let Ok(text) = answer
            //@ The epoch is the number of the reign. A larger one wins over a smaller one.
            && let (Some(leader), Some(epoch)) = (number(&text, "LeaderId"), number(&text, "LeaderEpoch"))
        {
            return (leader, epoch);
        }
    }
}

async fn create(family: &Family, name: &str) -> Res<&'static str> {
    let end = Instant::now() + Duration::from_secs(25);
    let six = Some(Duration::from_secs(6));
    while Instant::now() < end {
        let admin: AdminClient<DefaultClientContext> =
            ClientConfig::new().set("bootstrap.servers", &family.address).set_log_level(RDKafkaLogLevel::Emerg).create()?;
        let topic = NewTopic::new(name, 1, TopicReplication::Fixed(1));
        let options = AdminOptions::new().operation_timeout(six).request_timeout(six);
        let answer = admin.create_topics([&topic], &options).await;
        //@ After a time out we do not know whether the topic was made. This error is the proof that it was.
        if let Ok([Ok(_) | Err((_, RDKafkaErrorCode::TopicAlreadyExists))]) = answer.as_deref() {
            return Ok("created"); // or an earlier try had worked, only its answer was lost
        }
    }
    Ok("no decision in 25 seconds")
}

#[tokio::main]
async fn main() -> Res<()> {
    let mut family = Family::new(&[(1, "broker,controller"), (2, "broker,controller"), (3, "broker,controller")])?;
    let (leader, epoch) = quorum(&family);
    println!("a controller leads: {}   new topic: {}", (1..=3).contains(&leader), create(&family, "orders").await?);
    family.kill(leader)?;
    let (next, next_epoch) = quorum(&family);
    println!(
        "another one leads: {}   epoch went up: {}   new topic: {}",
        next != leader,
        next_epoch > epoch,
        create(&family, "refunds").await? //@ Two of three are a majority, so decisions go on.
    );
    family.kill(next)?;
    //@ One of three is not.
    println!("one of three left, new topic: {}", create(&family, "complaints").await?);
    Ok(())
}
