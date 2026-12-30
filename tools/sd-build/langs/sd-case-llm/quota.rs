//@note The twenty requests are threads with a connection each, and a Barrier lets them start at the same moment. The twenty lengths of the answers are written out. They are the ones that the Python program drew, so the numbers are the same.
// One team may use 30,000 tokens in this minute. Twenty requests arrive at the same moment.
use redis::{Client, Commands, Connection, RedisResult, Script};
use std::sync::Barrier;
use std::{env, thread};

const LIMIT: u32 = 30_000;
const PROMPT: u32 = 2_000; // a prompt has 2,000 tokens
const MAX: u32 = 1_000; // an answer has 1,000 at most

// what the model will really write, nobody knows it yet
const ANSWERS: [u32; 20] = [170, 205, 102, 419, 252, 295, 129, 96, 84, 60, 255, 331, 198, 441, 80, 163, 316, 324, 234, 191];

const RESERVE: &str = "
//@ Look and lend in one step. Nobody can come between.
local left = tonumber(redis.call('GET', KEYS[1]))
local need = tonumber(ARGV[2])
if left < need then return 0 end
redis.call('DECRBY', KEYS[1], need)
//@ The open loan has the name of the request.
redis.call('HSET', KEYS[2], ARGV[1], need)                      -- an open loan, with the name of the request
return 1";
const SETTLE: &str = "
local lent = redis.call('HGET', KEYS[2], ARGV[1])
//@ A second settlement finds no loan and changes nothing.
if not lent then return 0 end                                   -- settled before, so do nothing
redis.call('HDEL', KEYS[2], ARGV[1])
//@ What was lent and not used goes back.
redis.call('INCRBY', KEYS[1], tonumber(lent) - tonumber(ARGV[2]))
return 1";
const LEFT: &str = "left:team-tea";
const OPEN: &str = "open:team-tea";

fn call(script: &str, r: &mut Connection, request: usize, tokens: u32) -> RedisResult<bool> {
    Script::new(script).key(LEFT).key(OPEN).arg(request).arg(tokens).invoke(r)
}

/// Does the work of all twenty at the same moment and collects what each of them says.
fn together<T: Send>(redis: &Client, work: impl Fn(usize, &mut Connection) -> RedisResult<T> + Sync) -> RedisResult<Vec<T>> {
    let ready = Barrier::new(20);
    thread::scope(|scope| {
        let crew: Vec<_> = (0..20)
            .map(|n| {
                let (ready, work) = (&ready, &work);
                scope.spawn(move || {
                    let r = redis.get_connection();
                    ready.wait();
                    work(n, &mut r?)
                })
            })
            .collect();
        crew.into_iter().map(|t| t.join().expect("the thread is fine")).collect()
    })
}

/// Writes 30000 as 30,000.
fn thousands(n: u32) -> String {
    format!("{},{:03}", n / 1000, n % 1000)
}

fn main() -> RedisResult<()> {
    let redis = Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?;
    let mut r = redis.get_connection()?;

    let () = r.set("used", 0)?;
    let gate = Barrier::new(20);
    together(&redis, |n, r| {
        // look first, count when the answer is complete
        //@ The careless way: look now, count later.
        let used: RedisResult<u32> = r.get("used");
        gate.wait(); // all of them have looked, now the model works
        if used? < LIMIT {
            let () = r.incr("used", PROMPT + ANSWERS[n])?;
        }
        Ok(())
    })?;
    println!("look first, count later:   {} tokens used of {}", thousands(r.get("used")?), thousands(LIMIT));

    let () = r.set(LEFT, LIMIT)?;
    let answers = together(&redis, |n, r| call(RESERVE, r, n, PROMPT + MAX))?;
    let (passed, waiting): (Vec<usize>, Vec<usize>) = (0..20).partition(|n| answers[*n]);
    let left: u32 = r.get(LEFT)?;
    println!("reserve the largest case:  {} requests pass, {} are told to wait, left: {left}", passed.len(), waiting.len());

    let mut used = 0;
    for (request, answer) in passed.iter().zip(ANSWERS) {
        // the first one that passed gets the first answer
        //@ Every answer is ready and is settled.
        call(SETTLE, &mut r, *request, PROMPT + answer)?;
        used += PROMPT + answer;
    }
    call(SETTLE, &mut r, passed[0], PROMPT + ANSWERS[0])?; // the message comes a second time
    let left: u32 = r.get(LEFT)?;
    println!("after settling:            used {}, left {}, together {}", thousands(used), thousands(left), thousands(used + left));

    let mut more = 0;
    for request in waiting {
        //@ The ten that were refused try again.
        if call(RESERVE, &mut r, request, PROMPT + MAX)? {
            more += 1;
        }
    }
    let open: u32 = r.hlen(OPEN)?;
    println!("now also pass:             {more} more, open loans: {open}");
    Ok(())
}
