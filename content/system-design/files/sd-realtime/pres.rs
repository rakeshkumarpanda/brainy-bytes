// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "pres" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis in it.
// Save the file as src/main.rs and run it with cargo run.

// Who is online? Every device sends a sign of life each 10 seconds. Redis keeps the last one of each device.
use redis::{Client, Commands, Connection, RedisResult, Script};
use std::{env, error::Error, ops::Range};

const BEAT: i32 = 10;
const GRACE: i32 = 25; // a device may miss one beat and still counts as here

const SWEEP: &str = "
-- remove devices that were silent too long, and tell which people have no device left
local gone, dead = {}, redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])
for _, device in ipairs(dead) do
  redis.call('ZREM', KEYS[1], device)
  local person = string.match(device, '^[^/]+')
  if redis.call('HINCRBY', KEYS[2], person, -1) == 0 then
    redis.call('HDEL', KEYS[2], person)
    gone[#gone + 1] = person
  end
end
return gone
";

fn beat(redis: &mut Connection, device: &str, now: i32) -> RedisResult<()> {
    let new: u32 = redis.zadd("seen", device, now)?;
    if new == 1 {
        let person = device.split('/').next().unwrap_or(device);
        let devices: u32 = redis.hincr("devices", person, 1)?;
        if devices == 1 {
            println!("{now:4} s  {person} comes online with {device}");
        }
    }
    Ok(())
}

fn sweep(redis: &mut Connection, script: &Script, now: i32) -> RedisResult<()> {
    let gone: Vec<String> = script.key("seen").key("devices").arg(now - GRACE).invoke(redis)?;
    for person in gone {
        println!("{now:4} s  {person} goes offline");
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut redis = Client::open(url)?.get_connection()?;
    let script = Script::new(SWEEP);
    // every device with the seconds in which it sends nothing
    let devices: [(&str, Range<i32>); 3] = [("asha/phone", 30..999), ("asha/laptop", 60..999), ("ben/phone", 20..35)];
    // we play two minutes, second by second
    for now in 0..=120 {
        if now % BEAT == 0 {
            for (device, silent) in &devices {
                if !silent.contains(&now) {
                    beat(&mut redis, device, now)?;
                }
            }
        }
        if now % 5 == 0 {
            sweep(&mut redis, &script, now)?;
        }
        if now == 34 {
            let last: i32 = redis.zscore("seen", "ben/phone")?;
            println!("  34 s  Ben is in a tunnel, last sign {last} s, still shown as online");
        }
    }
    let online: Vec<String> = redis.hkeys("devices")?;
    println!("online at the end: {online:?}");
    Ok(())
}
