//@note The type Family is the helper from the program before this one, copied into this file. The crate writes the error NOT_ENOUGH_REPLICAS as NotEnoughReplicas.
// One partition on three brokers. Brokers die one after another, and the topic asks for two copies of each write.
use std::collections::HashMap;
use std::fs::{self, File};
use std::process::{self, Child, Command};
use std::time::Duration;
use std::{env, error::Error, thread};

use rdkafka::ClientConfig;
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::config::RDKafkaLogLevel;
use rdkafka::error::KafkaError;
use rdkafka::producer::{FutureProducer, FutureRecord};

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

fn settings(family: &Family) -> ClientConfig {
    let mut config = ClientConfig::new();
    config.set("bootstrap.servers", &family.address).set_log_level(RDKafkaLogLevel::Emerg);
    config
}

/// Asks for the leader of the partition and for the number of copies in sync.
fn state(admin: &AdminClient<DefaultClientContext>) -> (i32, usize) {
    loop {
        // a dead broker does not answer, and a new topic takes a moment, so ask again
        if let Ok(answer) = admin.inner().fetch_metadata(Some("payments"), Duration::from_secs(3))
            && let Some(p) = answer.topics().first().and_then(|topic| topic.partitions().first())
        {
            return (p.leader(), p.isr().len());
        }
        thread::sleep(Duration::from_millis(100));
    }
}

fn wait_until(admin: &AdminClient<DefaultClientContext>, copies: usize) {
    while !matches!(state(admin), (leader, isr) if isr == copies && leader != -1) {
        thread::sleep(Duration::from_millis(200));
    }
}

async fn write(family: &Family, admin: &AdminClient<DefaultClientContext>, text: &str, acks: &str) -> Res<()> {
    let p: FutureProducer = settings(family)
        .set("acks", acks)
        .set("enable.idempotence", "false")
        .set("retries", "0")
        .set("message.timeout.ms", "5000") //@ Give up after five seconds, so that a refusal becomes visible. A real producer would go on trying for two minutes.
        .create()?;
    //@ The broker answers with an offset or an error name.
    let answer = match p.send(FutureRecord::<(), _>::to("payments").payload(text), Duration::ZERO).await {
        Ok(saved) => format!("saved at offset {}", saved.offset),
        Err((KafkaError::MessageProduction(code), _)) => format!("{code:?}"),
        Err((other, _)) => return Err(other.into()),
    };
    println!("in sync {} of 3   write with acks={acks}: {answer}", state(admin).1);
    Ok(())
}

#[tokio::main]
async fn main() -> Res<()> {
    let mut family = Family::new(&[(1, "broker"), (2, "broker"), (3, "broker"), (9, "controller")])?;
    let admin: AdminClient<DefaultClientContext> = settings(&family).create()?;
    //@ Three copies, and each confirmed write must be on two of them.
    let topic = NewTopic::new("payments", 1, TopicReplication::Fixed(3)).set("min.insync.replicas", "2");
    for result in admin.create_topics([&topic], &AdminOptions::new()).await? {
        result.map_err(|(topic, code)| format!("{topic}: {code}"))?;
    }

    wait_until(&admin, 3);
    write(&family, &admin, "first", "all").await?;
    let (first_leader, _) = state(&admin);
    let others: Vec<i32> = (1..=3).filter(|n| *n != first_leader).collect();
    let (follower, other) = (others[0], others[1]);

    //@ First a follower dies.
    family.kill(follower)?;
    wait_until(&admin, 2);
    write(&family, &admin, "second", "all").await?;

    //@ Then the leader. Only one broker is left.
    family.kill(first_leader)?;
    wait_until(&admin, 1);
    println!("the leader died, a follower took over: {}", state(&admin).0 == other);
    write(&family, &admin, "third", "all").await?;
    //@ The same event without the promise.
    write(&family, &admin, "third", "1").await?;

    //@ The old leader comes back and must follow now.
    family.start(first_leader)?;
    wait_until(&admin, 2);
    println!("the old leader is back, as a follower: {}", state(&admin).0 == other);
    write(&family, &admin, "fourth", "all").await
}
