//@note For the crash the program starts itself again as a second process with one argument.
// One group of consumers on four partitions: who reads what, and what a crash repeats.
use std::process::{self, Command};
use std::time::{Duration, Instant};
use std::{env, error::Error};

use rdkafka::ClientConfig;
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::consumer::{BaseConsumer, CommitMode, Consumer};
use rdkafka::error::KafkaError;
use rdkafka::message::{BorrowedMessage, Message};
use rdkafka::producer::{BaseProducer, BaseRecord, Producer};

fn settings() -> ClientConfig {
    let mut config = ClientConfig::new();
    config.set("bootstrap.servers", env::var("SD_KAFKA").unwrap_or("localhost:9092".to_string()));
    config
}

fn member() -> Result<BaseConsumer, KafkaError> {
    let c: BaseConsumer = settings()
        .set("group.id", "invoices")
        .set("auto.offset.reset", "earliest")
        .set("enable.auto.commit", "false")
        .set("session.timeout.ms", "6000") //@ If the broker hears nothing for 6 seconds, the member counts as dead. The usual value is 45 seconds.
        .create()?;
    c.subscribe(&["orders"])?;
    Ok(c)
}

fn take(c: &BaseConsumer, count: usize) -> Result<Vec<BorrowedMessage<'_>>, KafkaError> {
    let mut got = vec![];
    while got.len() < count {
        if let Some(message) = c.poll(Duration::from_millis(500)) {
            got.push(message?);
        }
    }
    Ok(got)
}

fn texts(messages: &[BorrowedMessage]) -> Vec<String> {
    messages.iter().map(|m| String::from_utf8_lossy(m.payload().unwrap_or_default()).to_string()).collect()
}

/// This part runs in a process of its own.
fn crash() -> Result<(), KafkaError> {
    let c = member()?;
    let first = take(&c, 3)?;
    println!("worker 1 handles {:?}", texts(&first));
    //@ The saved place is behind the second event, so it says: next is event 3.
    c.commit_message(&first[1], CommitMode::Sync)?;
    //@ The process ends at once and leaves the group without a word.
    process::exit(1) // power failure: no goodbye to the broker
}

fn sizes(team: &[BaseConsumer]) -> Result<Vec<usize>, KafkaError> {
    let mut sizes = team.iter().map(|c| Ok(c.assignment()?.count())).collect::<Result<Vec<_>, KafkaError>>()?;
    sizes.sort_by(|a, b| b.cmp(a));
    Ok(sizes)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    if env::args().nth(1).as_deref() == Some("crash") {
        return Ok(crash()?);
    }
    let admin: AdminClient<DefaultClientContext> = settings().create()?;
    let orders = NewTopic::new("orders", 4, TopicReplication::Fixed(1));
    for result in admin.create_topics([&orders], &AdminOptions::new()).await? {
        result.map_err(|(topic, code)| format!("{topic}: {code}"))?;
    }

    let mut team = vec![];
    for size in [1, 2, 4, 5] {
        while team.len() < size {
            team.push(member()?);
        }
        let want: Vec<usize> = (0..size).map(|i| 4 / size + usize::from(i < 4 % size)).collect();
        //@ Every member must ask regularly. The assignment arrives while it asks.
        while sizes(&team)? != want {
            for c in &team {
                c.poll(Duration::from_millis(50)).transpose()?;
            }
        }
        println!("{size} in the group, partitions for each: {:?}", sizes(&team)?);
    }
    drop(team); // every member says goodbye

    let p: BaseProducer = settings().create()?;
    for n in 1..7 {
        p.send(BaseRecord::<(), _>::to("orders").payload(&format!("event {n}")).partition(0)).map_err(|(e, _)| e)?;
    }
    p.flush(Duration::from_secs(10))?;
    //@ The crash happens in a second process.
    Command::new(env::current_exe()?).arg("crash").status()?;
    let start = Instant::now();
    let c = member()?;
    //@ The next worker gets the partition after the timeout.
    println!("worker 2 handles {:?}", texts(&take(&c, 4)?));
    println!("worker 2 had to wait about {} seconds", (start.elapsed().as_secs_f64() / 3.0).round() * 3.0);
    Ok(())
}
