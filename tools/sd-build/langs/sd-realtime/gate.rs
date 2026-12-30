//@note A sync_channel with three places is the outbox of a line. Its method try_send gives an error at once when the channel is full, and never waits. Every line and every gateway has a thread here. A real gateway in Rust uses Tokio tasks, which are much lighter.
// Two gateways, four people, one Redis between them. A message must find people who are connected somewhere else.
use redis::{Client, Commands, Connection, RedisResult};
use serde_json::{Value, json};
use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::SeqCst};
use std::sync::mpsc::{Receiver, SyncSender, sync_channel};
use std::sync::{Arc, Mutex, PoisonError};
use std::{env, error::Error, thread, time::Duration};

/// Stands for one open WebSocket. inbox is what the gateway still has to send on this line.
struct Person {
    name: &'static str,
    room: &'static str,
    inbox: SyncSender<String>,
    got: Mutex<Vec<String>>,
    open: AtomicBool,
}

impl Person {
    fn new(name: &'static str, room: &'static str, slow: bool) -> Arc<Person> {
        //@ The limit for each line. Without it, one slow phone could fill the memory of the whole gateway.
        let (inbox, outbox) = sync_channel(3);
        let person = Arc::new(Person { name, room, inbox, got: Mutex::default(), open: AtomicBool::new(true) });
        let line = person.clone();
        thread::spawn(move || line.deliver(outbox, slow));
        person
    }

    fn deliver(&self, outbox: Receiver<String>, slow: bool) {
        for data in outbox {
            let message: Value = serde_json::from_str(&data).unwrap_or_default();
            let text = message["text"].as_str().unwrap_or("").to_string();
            self.got.lock().unwrap_or_else(PoisonError::into_inner).push(text);
            thread::sleep(Duration::from_secs(if slow { 60 } else { 0 }));
        }
    }
}

struct Gateway {
    redis: Connection,
    heard: Arc<AtomicU32>,
}

impl Gateway {
    /// Starts a gateway that these people are connected to.
    fn start(url: &str, people: &[&Arc<Person>]) -> RedisResult<Gateway> {
        let client = Client::open(url)?;
        let mut rooms: HashMap<String, Vec<Arc<Person>>> = HashMap::new();
        for person in people {
            rooms.entry(format!("room:{}", person.room)).or_default().push(Arc::clone(person));
        }
        let heard = Arc::new(AtomicU32::new(0));
        let (mut line, counter) = (client.get_connection()?, heard.clone());
        thread::spawn(move || listen(&mut line, &rooms, &counter).inspect_err(|error| eprintln!("the bus broke: {error}")).is_ok());
        Ok(Gateway { redis: client.get_connection()?, heard })
    }

    // any gateway can accept a message
    fn say(&mut self, who: &Person, text: &str) -> RedisResult<u32> {
        //@ Redis answers with the number of gateways that got a copy.
        self.redis.publish(format!("room:{}", who.room), json!({"from": who.name, "text": text}).to_string())
    }
}

fn listen(line: &mut Connection, rooms: &HashMap<String, Vec<Arc<Person>>>, heard: &AtomicU32) -> RedisResult<()> {
    let mut bus = line.as_pubsub();
    for room in rooms.keys() {
        //@ Only once for each room, not for each person.
        bus.subscribe(room)?;
    }
    loop {
        let event = bus.get_message()?;
        let data: String = event.get_payload()?;
        heard.fetch_add(1, SeqCst);
        for person in &rooms[event.get_channel_name()] {
            //@ The decision about slow clients: close the line. The client will come back and ask for what it missed.
            if person.inbox.try_send(data.clone()).is_err() {
                person.open.store(false, SeqCst); // this line cannot keep up
            }
        }
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let (asha, ben) = (Person::new("Asha", "tea", false), Person::new("Ben", "tea", false));
    let (carl, dev) = (Person::new("Carl", "tea", true), Person::new("Dev", "chess", false));
    let mut one = Gateway::start(&url, &[&asha, &dev])?;
    let two = Gateway::start(&url, &[&ben, &carl])?;
    let pause = |ms| thread::sleep(Duration::from_millis(ms));
    pause(200);
    println!("Asha says hello in room tea, gateways that listen there: {}", one.say(&asha, "hello")?);
    println!("Dev says check in room chess, gateways that listen there: {}", one.say(&dev, "check")?);
    pause(200);
    println!("gateway 1 heard {} messages, gateway 2 heard {}", one.heard.load(SeqCst), two.heard.load(SeqCst));
    for i in 1..6 {
        one.say(&asha, &format!("message {i}"))?;
        pause(20);
    }
    pause(200);
    for p in [asha, ben, carl, dev] {
        let state = if p.open.load(SeqCst) { "open  " } else { "CLOSED" };
        println!("{:5} {state} got [{}]", p.name, p.got.lock().unwrap_or_else(PoisonError::into_inner).join(", "));
    }
    Ok(())
}
