// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "resume" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis in it.
// Save the file as src/main.rs and run it with cargo run.

// Numbers and a short memory: a client that was away for a moment gets exactly what it missed.
use redis::streams::{StreamId, StreamRangeReply};
use redis::{Client, Commands, Connection, Script};
use std::{env, error::Error};

const KEEP: usize = 5; // the memory for each user: the last 5 events
const ADD: &str = "
local n = redis.call('INCR', KEYS[1])                          -- the next number of this user
redis.call('XADD', KEYS[2], 'MAXLEN', ARGV[2], n .. '-0', 'text', ARGV[1])
return n
";

struct Memory {
    redis: Connection,
    add: Script,
}

fn number(entry: &StreamId) -> Result<u32, Box<dyn Error>> {
    let (number, _) = entry.id.split_once('-').ok_or("a strange number")?;
    Ok(number.parse()?)
}

impl Memory {
    fn push(&mut self, user: &str, text: &str) -> Result<(), Box<dyn Error>> {
        let mut call = self.add.prepare_invoke();
        let _: u32 = call.key(format!("seq:{user}")).key(format!("events:{user}")).arg(text).arg(KEEP).invoke(&mut self.redis)?;
        Ok(())
    }

    fn resume(&mut self, user: &str, last: u32) -> Result<(&'static str, Vec<(u32, String)>), Box<dyn Error>> {
        let newest: Option<u32> = self.redis.get(format!("seq:{user}"))?;
        let newest = newest.unwrap_or(0);
        if last > newest {
            return Ok(("unknown number, load everything", vec![]));
        }
        let oldest: StreamRangeReply = self.redis.xrange_count(format!("events:{user}"), "-", "+", 1)?;
        if last < newest && number(&oldest.ids[0])? > last + 1 {
            return Ok(("too long away, load everything", vec![]));
        }
        let missed: StreamRangeReply = self.redis.xrange(format!("events:{user}"), format!("({last}-0"), "+")?; // everything after the last number
        let events = missed.ids.iter().map(|entry| Ok((number(entry)?, entry.get("text").unwrap_or_default())));
        Ok(("resumed", events.collect::<Result<_, Box<dyn Error>>>()?))
    }

    fn show(&mut self, title: &str, last: u32) -> Result<(), Box<dyn Error>> {
        let (verdict, missed) = self.resume("asha", last)?;
        println!("{title} {verdict} {missed:?}");
        Ok(())
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut memory = Memory { redis: Client::open(url)?.get_connection()?, add: Script::new(ADD) };
    for text in ["hello", "are you there", "see you at 8"] {
        memory.push("asha", text)?;
    }
    println!("Asha has seen up to number 3, then her line breaks");
    for text in ["bring tea", "and cups"] {
        memory.push("asha", text)?;
    }
    memory.show("back after a short tunnel:", 3)?;
    memory.show("nothing was missed:       ", 5)?;
    for i in 6..13 {
        memory.push("asha", &format!("message {i}"))?;
    }
    memory.show("back after a long flight: ", 5)?;
    let all: StreamRangeReply = memory.redis.xrange_all("events:asha")?;
    println!("events in memory: {:?}", all.ids.iter().map(number).collect::<Result<Vec<_>, _>>()?);
    memory.show("a number from nowhere:    ", 99)
}
