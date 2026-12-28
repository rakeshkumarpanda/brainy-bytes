// 6.5 Multi-tenancy: many customers on one system
// Program "quota" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add redis in it.
// Save the file as src/main.rs and run it with cargo run.

// Two limits for each customer: requests in a second, and expensive jobs at the same time. The plan decides the numbers.
use redis::{Client, Commands, Connection, RedisResult, Script};
use std::env;

struct Plan {
    rate: u32,
    burst: u32,
    jobs: u32,
}

const FREE: Plan = Plan { rate: 2, burst: 4, jobs: 1 };
const TEAM: Plan = Plan { rate: 20, burst: 40, jobs: 3 };

fn plan_of(tenant: &str) -> Plan {
    if tenant == "whale" { TEAM } else { FREE }
}

const BUCKET: &str = "
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local rate, burst, now = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local tokens = math.min(burst, (tonumber(b[1]) or burst) + (now - (tonumber(b[2]) or now)) * rate)
local ok = tokens >= 1
if ok then tokens = tokens - 1 end
redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'at', tostring(now))
redis.call('EXPIRE', KEYS[1], math.ceil(burst / rate) + 1)
if ok then return {1, '0'} end
return {0, tostring((1 - tokens) / rate)}
";

const SLOT: &str = "
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])         -- slots of workers that died
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
redis.call('ZADD', KEYS[1], ARGV[3], ARGV[4])
return 1
";

struct Limits {
    redis: Connection,
    bucket: Script,
    slot: Script,
}

impl Limits {
    fn request(&mut self, tenant: &str, now: u32) -> RedisResult<String> {
        let p = plan_of(tenant);
        let mut call = self.bucket.key(format!("rate:{tenant}"));
        let (ok, wait): (bool, f64) = call.arg(p.rate).arg(p.burst).arg(now).invoke(&mut self.redis)?;
        Ok(if ok { "200".into() } else { format!("429 try again in {wait:.1} s") })
    }

    fn requests(&mut self, tenant: &str, now: u32, count: usize) -> RedisResult<Vec<String>> {
        (0..count).map(|_| self.request(tenant, now)).collect()
    }

    fn begin(&mut self, tenant: &str, job: &str, now: u32) -> RedisResult<&'static str> {
        let lease = 300;
        let mut call = self.slot.key(format!("jobs:{tenant}"));
        let ok: bool = call.arg(now).arg(plan_of(tenant).jobs).arg(now + lease).arg(job).invoke(&mut self.redis)?;
        Ok(if ok { "started" } else { "waits" })
    }
}

fn main() -> RedisResult<()> {
    let url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut limits = Limits { redis: Client::open(url)?.get_connection()?, bucket: Script::new(BUCKET), slot: Script::new(SLOT) };

    let answers = limits.requests("whale", 100, 60)?;
    let served = answers.iter().filter(|answer| *answer == "200").count();
    println!("whale sends 60 requests at once: {served} served, the next answer: {}", answers[59]);
    println!("small, in the same moment:       {:?}", limits.requests("small", 100, 5)?);
    println!("small, one second later:         {:?}", limits.requests("small", 101, 3)?);

    let exports: RedisResult<Vec<_>> = (0..4).map(|i| limits.begin("whale", &format!("export-{i}"), 100)).collect();
    println!("whale starts four exports:       {:?}", exports?);
    println!("small starts one:                {}", limits.begin("small", "export-1", 100)?);
    let _: bool = limits.redis.zrem("jobs:whale", "export-0")?;
    println!("one of the whale is finished:    {}", limits.begin("whale", "export-3", 160)?);
    let (at_once, later) = (limits.begin("small", "export-2", 200)?, limits.begin("small", "export-2", 401)?);
    println!("a worker died without a word:    {at_once} | after its lease: {later}");
    Ok(())
}
