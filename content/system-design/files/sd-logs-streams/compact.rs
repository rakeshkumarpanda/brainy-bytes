// 5.1 Logs, Kafka and brokers
// Program "compact" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add tokio --features full and cargo add rdkafka --features cmake-build in it.
// Save the file as src/main.rs and run it with cargo run.

// A topic that keeps the last value of each key. Prices change, one product is removed.
use std::{collections::BTreeMap, env, error::Error, thread, time::Duration};

use rdkafka::ClientConfig;
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::consumer::{BaseConsumer, Consumer};
use rdkafka::error::KafkaError;
use rdkafka::message::Message;
use rdkafka::producer::{FutureProducer, FutureRecord};
use rdkafka::{Offset, TopicPartitionList};

fn settings() -> ClientConfig {
    let mut config = ClientConfig::new();
    config.set("bootstrap.servers", env::var("SD_KAFKA").unwrap_or("localhost:9092".to_string()));
    config
}

async fn write(p: &FutureProducer, key: &str, value: Option<&str>) -> Result<(), KafkaError> {
    let mut record = FutureRecord::to("prices").key(key);
    record.payload = value;
    p.send(record, Duration::from_secs(10)).await.map_err(|(e, _)| e)?;
    Ok(())
}

fn read() -> Result<Vec<String>, KafkaError> {
    let c: BaseConsumer = settings().set("group.id", "nobody").set("enable.partition.eof", "true").create()?;
    let mut start = TopicPartitionList::new();
    start.add_partition_offset("prices", 0, Offset::Offset(0))?;
    c.assign(&start)?;
    let mut rows = vec![];
    loop {
        match c.poll(Duration::from_secs(1)) {
            None => {}
            Some(Err(KafkaError::PartitionEOF(_))) => return Ok(rows),
            Some(Err(e)) => return Err(e),
            Some(Ok(m)) => {
                let key = String::from_utf8_lossy(m.key().unwrap_or_default());
                let value = m.payload().map_or("gone".into(), String::from_utf8_lossy);
                rows.push(format!("{}:{key}={value}", m.offset()));
            }
        }
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let admin: AdminClient<DefaultClientContext> = settings().create()?;
    let prices = NewTopic::new("prices", 1, TopicReplication::Fixed(1))
        .set("cleanup.policy", "compact") //@ Clean by key and not by age. The other two settings only make the demo quick.
        .set("segment.ms", "200")
        .set("min.cleanable.dirty.ratio", "0.01"); // for a demo only
    for result in admin.create_topics([&prices], &AdminOptions::new()).await? {
        result.map_err(|(topic, code)| format!("{topic}: {code}"))?;
    }
    let p: FutureProducer = settings().create()?;

    for (key, value) in [("tea", "40"), ("rice", "90"), ("tea", "42"), ("salt", "20"), ("tea", "45"), ("rice", "88")] {
        write(&p, key, Some(value)).await?;
    }
    write(&p, "salt", None).await?;
    println!("before: {}", read()?.join(" "));
    thread::sleep(Duration::from_millis(500)); // let the segment get old enough
    write(&p, "milk", Some("30")).await?; // a new segment begins, the old one may be cleaned
    while read()?.len() > 5 {
        thread::sleep(Duration::from_millis(500));
    }
    println!("after:  {}", read()?.join(" "));
    let rows = read()?;
    let mut table = BTreeMap::new();
    for (key, value) in rows.iter().filter_map(|row| row.split_once(':')?.1.split_once('=')) {
        table.insert(key, value);
    }
    table.retain(|_, value| *value != "gone");
    println!("the current prices: {table:?}");
    Ok(())
}
