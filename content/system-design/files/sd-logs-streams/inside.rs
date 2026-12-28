// 5.1 Logs, Kafka and brokers
// Program "inside" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add tokio --features full and cargo add rdkafka --features cmake-build in it.
// Save the file as src/main.rs and run it with cargo run.

// What a partition is on the disk, and what sending in batches is worth.
use std::process::Command;
use std::time::{Duration, Instant};
use std::{env, error::Error, fs};

use rdkafka::ClientConfig;
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, ResourceSpecifier, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::producer::{BaseProducer, BaseRecord, FutureProducer, FutureRecord, Producer};

fn settings() -> ClientConfig {
    let mut config = ClientConfig::new();
    config.set("bootstrap.servers", env::var("SD_KAFKA").unwrap_or("localhost:9092".to_string()));
    config
}

/// Writes 1234567 as 1,234,567.
fn commas(n: u64) -> String {
    let mut text = n.to_string();
    for i in (1..text.len()).filter(|i| (text.len() - i) % 3 == 0).rev().collect::<Vec<_>>() {
        text.insert(i, ',');
    }
    text
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let admin: AdminClient<DefaultClientContext> = settings().create()?;
    let views = NewTopic::new("views", 1, TopicReplication::Fixed(1)).set("segment.bytes", "4194304"); //@ Small files of 4 MB, so that we get to see several.
    let single = NewTopic::new("single", 1, TopicReplication::Fixed(1));
    for result in admin.create_topics([&views, &single], &AdminOptions::new()).await? {
        result.map_err(|(topic, code)| format!("{topic}: {code}"))?;
    }
    let event = format!("{:100}", r#"{"page": "/product/88", "user": "u-1042", "country": "IN", "ms": 1735123456789}"#);

    let p: BaseProducer = settings()
        .set("linger.ms", "5") //@ Wait up to 5 ms for more events before a batch leaves.
        .set("queue.buffering.max.messages", "200000")
        .create()?;
    let start = Instant::now();
    for _ in 0..100_000 {
        p.send(BaseRecord::<(), _>::to("views").payload(&event)).map_err(|(e, _)| e)?;
    }
    p.flush(Duration::from_secs(30))?;
    let together = 100_000.0 / start.elapsed().as_secs_f64();

    let p: FutureProducer = settings().set("linger.ms", "0").create()?;
    let start = Instant::now();
    for _ in 0..2_000 {
        let record = FutureRecord::<(), _>::to("single").payload(&event);
        p.send(record, Duration::from_secs(5)).await.map_err(|(e, _)| e)?; // wait for the answer after each single event
    }
    let alone = 2_000.0 / start.elapsed().as_secs_f64();
    println!("one by one {} per second, in batches {} per second", commas(alone as u64), commas(together as u64));

    let answers = admin.describe_configs(&[ResourceSpecifier::Broker(1)], &AdminOptions::new()).await?;
    let config = answers.into_iter().next().ok_or("no answer")??;
    let folder = config.get("log.dirs").and_then(|entry| entry.value.clone()).ok_or("no folder")?;
    let mut files: Vec<_> = fs::read_dir(format!("{folder}/views-0"))?.collect::<Result<_, _>>()?;
    files.sort_by_key(|f| f.file_name());
    for file in files {
        let name = file.file_name().to_string_lossy().to_string();
        if name.ends_with(".log") || name.ends_with(".index") {
            println!("{name:28} {:>10} bytes", commas(file.metadata()?.len()));
        }
    }
    let home = env::var("SD_KAFKA_HOME").or(env::var("HOME").map(|h| h + "/kafka"))?;
    let one = format!("{folder}/views-0/00000000000000000000.log");
    let out = Command::new(format!("{home}/bin/kafka-dump-log.sh")).args(["--files", &one]).output()?;
    let text = String::from_utf8_lossy(&out.stdout);
    let second = text.lines().filter(|line| line.starts_with("baseOffset")).nth(1).ok_or("only one batch")?;
    println!("{}", second.split(" baseSequence").next().unwrap_or(second));
    Ok(())
}
