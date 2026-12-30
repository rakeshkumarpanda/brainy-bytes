//@note For the crash the program starts itself again as a second process with one argument. The crate rdkafka uses the same C library as the Python version, so the settings have the same names.
// Read orders, write invoices, save the place: all in one Kafka transaction. A crash in the middle, and a zombie.
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::consumer::{BaseConsumer, Consumer};
use rdkafka::error::KafkaError;
use rdkafka::message::{BorrowedMessage, Message};
use rdkafka::producer::{BaseProducer, BaseRecord, Producer};
use rdkafka::{ClientConfig, Offset, TopicPartitionList};
use std::process::{self, Command};
use std::{env, error::Error, time::Duration};

type Res<T> = Result<T, Box<dyn Error>>;

const WAIT: Duration = Duration::from_secs(10);

fn settings() -> ClientConfig {
    let mut config = ClientConfig::new();
    config.set("bootstrap.servers", env::var("SD_KAFKA").unwrap_or("localhost:9092".into()));
    config.set("log_level", "0");
    config
}

fn writer() -> Res<BaseProducer> {
    //@ The name that survives a restart. It is not the producer id.
    let p: BaseProducer = settings().set("transactional.id", "invoice-maker").create()?;
    //@ Ends an open transaction of the same name and shuts out older writers.
    p.init_transactions(WAIT)?; // ends what an earlier writer of this name left open
    Ok(p)
}

fn send(p: &BaseProducer, topic: &str, text: &str) -> Res<()> {
    p.send(BaseRecord::<(), _>::to(topic).payload(text)).map_err(|(error, _)| error)?;
    Ok(p.flush(WAIT)?)
}

fn text(m: &BorrowedMessage) -> String {
    String::from_utf8_lossy(m.payload().unwrap_or_default()).to_string()
}

fn make_invoices(crash_after: Option<u32>) -> Res<u32> {
    let p = writer()?;
    let c: BaseConsumer = settings()
        .set("group.id", "invoice-maker")
        .set("auto.offset.reset", "earliest")
        //@ The place must be saved inside the transaction and nowhere else.
        .set("enable.auto.commit", "false")
        .set("enable.partition.eof", "true")
        .set("session.timeout.ms", "6000")
        .create()?;
    c.subscribe(&["orders"])?;
    let mut done = 0;
    loop {
        let m = match c.poll(Duration::from_secs(1)) {
            None => continue,
            Some(Err(KafkaError::PartitionEOF(_))) => return Ok(done),
            Some(message) => message?,
        };
        //@ From here everything belongs together.
        p.begin_transaction()?;
        send(&p, "invoices", &text(&m).replace("order", "invoice"))?; // the invoice is in the log now
        if Some(done) == crash_after {
            //@ The invoice is written, the place is not saved, the program is gone.
            process::exit(1); // and the place is not saved
        }
        let mut place = TopicPartitionList::new();
        place.add_partition_offset("orders", 0, Offset::Offset(m.offset() + 1))?;
        //@ The new place of the group becomes a part of the transaction.
        p.send_offsets_to_transaction(&place, &c.group_metadata().ok_or("not in a group")?, WAIT)?;
        p.commit_transaction(WAIT)?;
        done += 1;
    }
}

fn read(level: &str) -> Res<Vec<String>> {
    let c: BaseConsumer = settings()
        .set("group.id", "look")
        .set("enable.partition.eof", "true")
        //@ The reader decides whether it cares.
        .set("isolation.level", level)
        .create()?;
    let mut start = TopicPartitionList::new();
    start.add_partition_offset("invoices", 0, Offset::Beginning)?;
    c.assign(&start)?;
    let mut rows = vec![];
    loop {
        match c.poll(Duration::from_secs(1)) {
            None => {}
            Some(Err(KafkaError::PartitionEOF(_))) => return Ok(rows),
            Some(message) => rows.push(text(&message?)),
        }
    }
}

#[tokio::main]
async fn main() -> Res<()> {
    if env::args().nth(1).as_deref() == Some("crash") {
        make_invoices(Some(1))?;
    }
    let admin: AdminClient<DefaultClientContext> = settings().create()?;
    let topics = ["orders", "invoices"].map(|name| NewTopic::new(name, 1, TopicReplication::Fixed(1)));
    for result in admin.create_topics(&topics, &AdminOptions::new()).await? {
        result.map_err(|(topic, code)| format!("{topic}: {code}"))?;
    }
    let p: BaseProducer = settings().create()?;
    for n in 1..=3 {
        send(&p, "orders", &format!("order {n}"))?;
    }

    Command::new(env::current_exe()?).arg("crash").status()?;
    println!("the first maker crashed at order 2");
    println!("the second maker did {} orders", make_invoices(None)?);
    println!("read_uncommitted sees: {:?}", read("read_uncommitted")?);
    println!("read_committed sees:   {:?}", read("read_committed")?);

    let old = writer()?;
    old.begin_transaction()?;
    send(&old, "invoices", "invoice from a zombie")?;
    //@ A second writer with the same name. From now on the first one is a zombie.
    let _new = writer()?; // the same name: the old one must stop
    if let Err(KafkaError::Transaction(error)) = old.commit_transaction(WAIT) {
        println!("the old writer wants to commit: {:?}", error.code());
    }
    println!("read_committed sees:   {} invoices", read("read_committed")?.len());
    Ok(())
}
