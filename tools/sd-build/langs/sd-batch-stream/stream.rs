//@note Each run of the job is this same program, started again as a second process. The state is a struct with three maps, and serde turns it into the text for the checkpoint and back.
//@varies The random numbers are others than those of Python, so the sums are others. The careless job is wrong in the same way, and the safe job is right.
// A stream job on a real Kafka: sums per minute of event time. It is killed twice and must still be right.
use postgres::{Client, NoTls};
use rand::{RngExt, SeedableRng, rngs::StdRng};
use rdkafka::admin::{AdminClient, AdminOptions, NewTopic, TopicReplication};
use rdkafka::client::DefaultClientContext;
use rdkafka::consumer::{BaseConsumer, Consumer};
use rdkafka::error::KafkaError;
use rdkafka::message::Message;
use rdkafka::producer::{BaseProducer, BaseRecord, Producer};
use rdkafka::{ClientConfig, Offset, TopicPartitionList};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, VecDeque};
use std::process::{self, Command};
use std::{env, error::Error, time::Duration};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;
type Counts = BTreeMap<i32, i32>;

const PARTITIONS: i32 = 2;
const SLACK: i32 = 8; // an event may be 8 seconds late in its partition

#[derive(Serialize, Deserialize)]
struct Sale {
    at: i32,
    rupees: i32,
}

#[derive(Default, Serialize, Deserialize)]
struct State {
    place: BTreeMap<i32, i64>, // partition -> offset of the next event
    seen: Counts,              // partition -> newest second
    open: Counts,              // begin of the minute -> rupees
}

fn settings() -> ClientConfig {
    let mut config = ClientConfig::new();
    config.set("bootstrap.servers", env::var("SD_KAFKA").unwrap_or("localhost:9092".into()));
    config
}

fn read_from(partition: i32, place: i64) -> Result<BaseConsumer, KafkaError> {
    let mut config = settings();
    config.set("group.id", "job").set("enable.auto.commit", "false").set("enable.partition.eof", "true");
    let c: BaseConsumer = config.create()?;
    let mut start = TopicPartitionList::new();
    start.add_partition_offset("sales", partition, Offset::Offset(place))?;
    c.assign(&start)?;
    Ok(c)
}

/// Read, add up, and every 200 events write a checkpoint: state, places and results.
fn job(db: &mut Client, safe: bool, die_after: u32) -> Res<()> {
    //@ Begin with the last checkpoint, or with nothing.
    let mut s = match db.query_opt("SELECT state::text FROM checkpoint", &[])? {
        Some(row) => serde_json::from_str(row.get(0))?,
        None => State::default(),
    };
    let mut readers = VecDeque::new();
    for p in 0..PARTITIONS {
        //@ The place comes from the checkpoint and not from Kafka.
        readers.push_back(read_from(p, s.place.get(&p).copied().unwrap_or(0))?);
    }
    let mut done = 0;
    db.batch_execute("BEGIN")?;
    //@ So that the run is the same each time.
    while let Some(c) = readers.pop_front() {
        // the partitions take turns
        let m = match c.poll(Duration::from_secs(1)) {
            Some(Err(KafkaError::PartitionEOF(_))) => continue, // this partition has nothing more
            Some(m) => m?.detach(),
            None => {
                readers.push_front(c); // nothing yet, ask the same one again
                continue;
            }
        };
        readers.push_back(c);
        let event: Sale = serde_json::from_slice(m.payload().unwrap_or_default())?;
        *s.open.entry(event.at - event.at % 60).or_default() += event.rupees;
        let newest = s.seen.entry(m.partition()).or_default();
        *newest = event.at.max(*newest);
        s.place.insert(m.partition(), m.offset() + 1);
        if s.seen.len() == PARTITIONS as usize {
            let slowest = s.seen.values().min().copied().unwrap_or(0);
            //@ The slowest partition, minus 8 seconds.
            close(db, &mut s, slowest - SLACK, safe)?; // the watermark: the slowest partition decides
        }
        done += 1;
        if done == die_after {
            process::exit(1);
        }
        //@ Our barrier: after every 200 events.
        if done % 200 == 0 {
            save(db, &s)?;
        }
    }
    close(db, &mut s, i32::MAX, safe)?;
    save(db, &s)
}

fn close(db: &mut Client, s: &mut State, mark: i32, safe: bool) -> Res<()> {
    while let Some(window) = s.open.first_entry().filter(|window| *window.key() <= mark - 60) {
        let (minute, rupees) = window.remove_entry();
        //@ It adds to an existing row. A repetition would count twice.
        db.execute(
            "INSERT INTO result VALUES ($1, $2) ON CONFLICT (minute) DO UPDATE SET rupees = result.rupees + excluded.rupees",
            &[&minute, &rupees],
        )?;
    }
    //@ The careless version commits the results on their own.
    if !safe {
        db.batch_execute("COMMIT; BEGIN")?; // results at once, state later: two moments
    }
    Ok(())
}

fn save(db: &mut Client, s: &State) -> Res<()> {
    db.execute("DELETE FROM checkpoint", &[])?;
    db.execute("INSERT INTO checkpoint VALUES ($1::text::jsonb)", &[&serde_json::to_string(s)?])?;
    //@ One commit for all three. This is the whole secret.
    Ok(db.batch_execute("COMMIT; BEGIN")?) // results, places and state become valid together
}

/// The admin client of rdkafka can only be used with await, so this one function gets a small runtime of its own.
#[tokio::main(flavor = "current_thread")]
async fn create_topic() -> Res<()> {
    let admin: AdminClient<DefaultClientContext> = settings().create()?;
    let sales = NewTopic::new("sales", PARTITIONS, TopicReplication::Fixed(1));
    for result in admin.create_topics([&sales], &AdminOptions::new()).await? {
        result.map_err(|(topic, code)| format!("{topic}: {code}"))?;
    }
    Ok(())
}

fn write_sales() -> Res<Counts> {
    create_topic()?;
    let producer: BaseProducer = settings().create()?;
    let (mut rng, mut right) = (StdRng::seed_from_u64(5), Counts::new());
    for n in 0..3000 {
        let sale = Sale { at: 0.max(n / 5 - rng.random_range(0..8)), rupees: rng.random_range(1..100) }; // up to 7 seconds out of order
        *right.entry(sale.at - sale.at % 60).or_default() += sale.rupees;
        let text = serde_json::to_string(&sale)?;
        let record = BaseRecord::<(), _>::to("sales").partition(n % PARTITIONS).payload(&text);
        producer.send(record).map_err(|(error, _)| error)?;
    }
    producer.flush(Duration::from_secs(10))?;
    Ok(right)
}

fn main() -> Res<()> {
    let mut db = Client::connect(&env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into()), NoTls)?;
    let args: Vec<String> = env::args().skip(1).collect();
    if let [how, die_after] = args.as_slice() {
        return job(&mut db, how == "safe", die_after.parse()?);
    }
    let right = write_sales()?;
    println!("a batch run over everything: {} rupees in {} minutes", right.values().sum::<i32>(), right.len());

    for how in ["careless", "safe"] {
        db.batch_execute(
            "DROP TABLE IF EXISTS checkpoint, result;
             CREATE TABLE checkpoint (state jsonb);
             CREATE TABLE result (minute int PRIMARY KEY, rupees int)",
        )?;
        //@ Two crashes, then a run to the end.
        for die_after in ["990", "790", "0"] {
            Command::new(env::current_exe()?).args([how, die_after]).status()?;
        }
        let rows = db.query("SELECT minute, rupees FROM result", &[])?;
        let got: Counts = rows.iter().map(|row| (row.get(0), row.get(1))).collect();
        let off = right.iter().map(|(m, rupees)| (m / 60, got.get(m).unwrap_or(&0) - rupees));
        let wrong: Vec<String> = off.filter(|&(_, n)| n != 0).map(|(m, n)| format!("{m}: {n:+}")).collect();
        println!("{how:9} {} rupees, wrong minutes: {wrong:?}", got.values().sum::<i32>());
    }
    Ok(())
}
