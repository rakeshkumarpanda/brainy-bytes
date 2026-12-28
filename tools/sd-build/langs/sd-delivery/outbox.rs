//@note The crate postgres talks to the database and rdkafka to the log. The random id of an event is made by the function gen_random_uuid of Postgres in the statement that writes the event.
// An order must be in the database and an event about it in the log. The shop crashes between the two at order 2.
use postgres::{Client, GenericClient, NoTls};
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::consumer::{BaseConsumer, Consumer};
use rdkafka::error::KafkaError;
use rdkafka::message::{Header, Message, OwnedHeaders};
use rdkafka::producer::{BaseProducer, BaseRecord, Producer};
use rdkafka::{ClientConfig, Offset, TopicPartitionList};
use std::{env, error::Error, fmt, time::Duration};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;

#[derive(Debug)]
struct Crash;

impl fmt::Display for Crash {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "the shop crashed")
    }
}

impl Error for Crash {}

struct Shop {
    db: Client,
    producer: BaseProducer,
}

fn settings() -> ClientConfig {
    let mut config = ClientConfig::new();
    config.set("bootstrap.servers", env::var("SD_KAFKA").unwrap_or("localhost:9092".into()));
    config
}

fn save(db: &mut impl GenericClient, order: i32) -> Res<()> {
    db.execute("INSERT INTO orders VALUES ($1)", &[&order])?;
    Ok(())
}

impl Shop {
    fn send(&self, topic: &str, order: i32) -> Res<()> {
        let (key, event) = (order.to_string(), format!("order {order} placed"));
        self.producer.send(BaseRecord::to(topic).key(&key).payload(&event)).map_err(|(error, _)| error)?;
        Ok(self.producer.flush(Duration::from_secs(10))?)
    }

    //@ The common way. It works in every test.
    fn database_first(&mut self, order: i32, crash: bool, topic: &str) -> Res<()> {
        save(&mut self.db, order)?;
        if crash {
            return Err(Crash.into());
        }
        self.send(topic, order)
    }

    //@ The same two steps, turned round.
    fn log_first(&mut self, order: i32, crash: bool, topic: &str) -> Res<()> {
        self.send(topic, order)?;
        if crash {
            return Err(Crash.into());
        }
        save(&mut self.db, order)
    }

    fn with_outbox(&mut self, order: i32, crash: bool, _topic: &str) -> Res<()> {
        //@ One transaction for the order and the note. Leaving the function without a commit takes both back.
        let mut tx = self.db.transaction()?; // the order and the note about it, together
        save(&mut tx, order)?;
        if crash {
            return Err(Crash.into());
        }
        let (key, event) = (order.to_string(), format!("order {order} placed"));
        //@ An id for the reader, a key for the partition, and the event itself.
        tx.execute("INSERT INTO outbox (id, key, event) VALUES (gen_random_uuid(), $1, $2)", &[&key, &event])?;
        Ok(tx.commit()?)
    }

    /// Carry the notes from the table to the log, oldest first. Run it again and again.
    fn relay(&mut self, topic: &str) -> Res<()> {
        let mut tx = self.db.transaction()?;
        //@ Lock the rows, so that a second relay cannot take the same ones.
        let rows = tx.query("SELECT nr, id::text, key, event FROM outbox ORDER BY nr LIMIT 100 FOR UPDATE", &[])?;
        for row in &rows {
            let headers = OwnedHeaders::new().insert(Header { key: "id", value: Some(row.get::<_, &str>("id")) });
            let note = BaseRecord::to(topic).key(row.get::<_, &str>("key")).payload(row.get::<_, &str>("event"));
            self.producer.send(note.headers(headers)).map_err(|(error, _)| error)?;
        }
        //@ Wait until Kafka has confirmed everything.
        self.producer.flush(Duration::from_secs(10))?; // first the log has them for certain
        let numbers: Vec<i64> = rows.iter().map(|row| row.get("nr")).collect();
        //@ Only now the notes may go. A crash one line above sends them again.
        tx.execute("DELETE FROM outbox WHERE nr = ANY($1)", &[&numbers])?;
        Ok(tx.commit()?)
    }
}

fn events(topic: &str) -> Res<Vec<i32>> {
    let c: BaseConsumer = settings().set("group.id", "check").set("enable.partition.eof", "true").create()?;
    let mut start = TopicPartitionList::new();
    start.add_partition_offset(topic, 0, Offset::Beginning)?;
    c.assign(&start)?;
    let mut found = vec![];
    loop {
        match c.poll(Duration::from_secs(1)) {
            None => {}
            Some(Err(KafkaError::PartitionEOF(_))) => return Ok(found),
            Some(message) => found.push(String::from_utf8_lossy(message?.key().unwrap_or_default()).parse()?),
        }
    }
}

fn minus(all: &[i32], others: &[i32]) -> Vec<i32> {
    all.iter().copied().filter(|order| !others.contains(order)).collect()
}

/// The admin client of rdkafka can only be used with await, so this one function gets a small runtime of its own.
#[tokio::main(flavor = "current_thread")]
async fn create_topic(name: &str) -> Res<()> {
    let admin: AdminClient<DefaultClientContext> = settings().create()?;
    let topic = NewTopic::new(name, 1, TopicReplication::Fixed(1));
    for result in admin.create_topics([&topic], &AdminOptions::new()).await? {
        result.map_err(|(topic, code)| format!("{topic}: {code}"))?;
    }
    Ok(())
}

fn main() -> Res<()> {
    let link = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    let mut shop = Shop { db: Client::connect(&link, NoTls)?, producer: settings().create()? };
    type Way = fn(&mut Shop, i32, bool, &str) -> Res<()>;
    let ways: [(&str, Way); 3] =
        [("database_first", Shop::database_first), ("log_first", Shop::log_first), ("with_outbox", Shop::with_outbox)];

    for (topic, way) in ways {
        create_topic(topic)?;
        shop.db.batch_execute(
            "DROP TABLE IF EXISTS orders, outbox;
             CREATE TABLE orders (id int PRIMARY KEY);
             CREATE TABLE outbox (nr bigint GENERATED ALWAYS AS IDENTITY, id uuid, key text, event text)",
        )?;
        for order in 1..=3 {
            match way(&mut shop, order, order == 2, topic) {
                Err(error) if !error.is::<Crash>() => return Err(error),
                _ => {}
            }
        }
        if topic == "with_outbox" {
            shop.relay(topic)?;
        }
        let rows = shop.db.query("SELECT id FROM orders ORDER BY id", &[])?;
        let in_db: Vec<i32> = rows.iter().map(|row| row.get(0)).collect();
        let in_log = events(topic)?;
        let (silent, ghosts) = (minus(&in_db, &in_log), minus(&in_log, &in_db));
        println!("{topic:15} database {in_db:?}  log {in_log:?}  without an event: {silent:?}  about nothing: {ghosts:?}");
    }
    Ok(())
}
