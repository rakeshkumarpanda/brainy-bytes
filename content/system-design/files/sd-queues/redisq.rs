// 2.5 Queues and async work
// Program "redisq" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis in it.
// Save the file as src/main.rs and run it with cargo run.

// A queue on a real Redis stream: receive, acknowledge, a crashed worker, and a message that never works.
use redis::streams::{StreamAutoClaimOptions, StreamAutoClaimReply, StreamId, StreamPendingCountReply, StreamPendingReply, StreamReadOptions, StreamReadReply};
use redis::{Commands, Connection, RedisResult};
use std::{env, thread, time::Duration};

const QUEUE: &str = "mail";
const TEAM: &str = "senders";
const DEAD: &str = "mail:dead";
const VISIBILITY: u64 = 300; // milliseconds a worker may be silent before others may take its message
const MAX_TRIES: usize = 3;

/// First a message whose worker went silent, else a new one.
fn receive(r: &mut Connection, worker: &str) -> RedisResult<Option<StreamId>> {
    let old: StreamAutoClaimReply = r.xautoclaim_options(QUEUE, TEAM, worker, VISIBILITY, "0", StreamAutoClaimOptions::default().count(1))?;
    if let Some(message) = old.claimed.into_iter().next() {
        return Ok(Some(message));
    }
    let options = StreamReadOptions::default().group(TEAM, worker).count(1);
    let fresh: Option<StreamReadReply> = r.xread_options(&[QUEUE], &[">"], &options)?;
    Ok(fresh.into_iter().flat_map(|reply| reply.keys).flat_map(|stream| stream.ids).next())
}

fn text_of(message: &StreamId) -> String {
    message.get("text").unwrap_or_default()
}

fn work(r: &mut Connection, worker: &str) -> RedisResult<bool> {
    let Some(message) = receive(r, worker)? else { return Ok(false) };
    let (id, text) = (&message.id, text_of(&message));
    let pending: StreamPendingCountReply = r.xpending_count(QUEUE, TEAM, id, id, 1)?;
    let tries = pending.ids.first().map_or(0, |entry| entry.times_delivered);
    if tries > MAX_TRIES {
        let _: String = r.xadd(DEAD, "*", &[("text", &text), ("tries", &(tries - 1).to_string())])?;
        let _: usize = r.xack(QUEUE, TEAM, &[id])?;
        println!("{worker}: '{text}' failed {} times, moved to the dead letter queue", tries - 1);
    } else if text.contains("{{") {
        println!("{worker}: '{text}' try {tries} fails, no ack");
    } else {
        let _: usize = r.xack(QUEUE, TEAM, &[id])?;
        println!("{worker}: '{text}' sent on try {tries}, ack");
    }
    Ok(true)
}

fn pending(r: &mut Connection) -> RedisResult<usize> {
    let reply: StreamPendingReply = r.xpending(QUEUE, TEAM)?;
    Ok(reply.count())
}

fn main() -> RedisResult<()> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let r = &mut redis::Client::open(url)?.get_connection()?;
    let () = r.xgroup_create_mkstream(QUEUE, TEAM, "0")?;
    for text in ["welcome asha", "welcome ben", "BROKEN {{name}}", "welcome chen"] {
        let _: String = r.xadd(QUEUE, "*", &[("text", text)])?;
    }

    if let Some(message) = receive(r, "ana")? {
        println!("ana: takes '{}' and crashes before the ack", text_of(&message));
    }
    println!("messages without an ack: {}", pending(r)?);
    while work(r, "bo")? {}
    println!("bo: nothing to do");
    while pending(r)? > 0 {
        thread::sleep(Duration::from_millis(VISIBILITY + 50)); // silent messages become visible again
        while work(r, "bo")? {}
    }
    let dead: usize = r.xlen(DEAD)?;
    println!("without an ack: {}   in the dead letter queue: {dead}", pending(r)?);
    Ok(())
}
