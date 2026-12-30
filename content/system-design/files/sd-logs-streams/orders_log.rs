// 5.1 Logs, Kafka and brokers
// Program "orders_log" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add tokio --features full and cargo add rdkafka --features cmake-build in it.
// Save the file as src/main.rs and run it with cargo run.

// Orders on a real Kafka broker: three partitions, a key, two independent readers, and reading again.
use std::{collections::HashSet, env, error::Error, time::Duration};

use rdkafka::ClientConfig;
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::consumer::{BaseConsumer, CommitMode, Consumer};
use rdkafka::error::KafkaError;
use rdkafka::message::Message;
use rdkafka::producer::{BaseProducer, BaseRecord, Producer};

type Row = (i32, i64, String, String); // partition, offset, key, value

fn settings() -> ClientConfig {
    let mut config = ClientConfig::new();
    config.set("bootstrap.servers", env::var("SD_KAFKA").unwrap_or("localhost:9092".to_string()));
    config
}

/// Read as a member of this group until every partition is at its end, then save the positions.
fn read_all(group: &str) -> Result<Vec<Row>, KafkaError> {
    let c: BaseConsumer = settings()
        .set("group.id", group) //@ The place of the reader is stored under this name.
        .set("auto.offset.reset", "earliest") //@ A group without a saved place starts at the oldest event and not at the newest.
        .set("enable.auto.commit", "false") //@ We decide ourselves when the place is saved.
        .set("enable.partition.eof", "true")
        .create()?;
    c.subscribe(&["orders"])?;
    let (mut seen, mut at_end) = (vec![], HashSet::new());
    while at_end.len() < 3 {
        match c.poll(Duration::from_secs(1)) {
            None => {}
            Some(Err(KafkaError::PartitionEOF(partition))) => {
                at_end.insert(partition);
            }
            Some(Err(e)) => return Err(e),
            Some(Ok(m)) => {
                let text = |bytes: Option<&[u8]>| String::from_utf8_lossy(bytes.unwrap_or_default()).to_string();
                seen.push((m.partition(), m.offset(), text(m.key()), text(m.payload())));
            }
        }
    }
    if !seen.is_empty() {
        c.commit_consumer_state(CommitMode::Sync)?;
    }
    seen.sort();
    Ok(seen)
}

fn write(events: &[&str]) -> Result<(), KafkaError> {
    let p: BaseProducer = settings().create()?;
    for event in events {
        let (order, what) = event.split_once(' ').unwrap_or((event, ""));
        p.send(BaseRecord::to("orders").key(order).payload(what)).map_err(|(e, _)| e)?;
    }
    p.flush(Duration::from_secs(10)) // wait until the broker has everything
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let admin: AdminClient<DefaultClientContext> = settings().create()?;
    let orders = NewTopic::new("orders", 3, TopicReplication::Fixed(1));
    for result in admin.create_topics([&orders], &AdminOptions::new()).await? {
        result.map_err(|(topic, code)| format!("{topic}: {code}"))?;
    }
    write(&["A placed", "B placed", "C placed", "A paid", "B paid", "A sent", "C cancelled", "B sent"])?;

    println!("partition  offset  key  event");
    for (partition, offset, key, value) in read_all("invoices")? {
        println!("{partition:9}  {offset:6}  {key:3}  {value}");
    }

    println!("invoices reads again:    {} events", read_all("invoices")?.len());
    println!("statistics starts late:  {} events", read_all("statistics")?.len());
    write(&["A returned"])?;
    println!("invoices, after one more: {:?}", read_all("invoices")?);
    Ok(())
}
