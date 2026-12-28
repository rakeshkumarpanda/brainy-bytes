//@note The compiler of Rust prevents data races in the memory of one program. It cannot see a race in Redis, so this mistake is as easy to make here as anywhere else. Each of the 20 threads has its own connection.
// 20 requests of one customer arrive on many app servers in the same moment. The limit is 10.
use redis::{Client, Commands, Connection, RedisResult};
use std::sync::Barrier;
use std::{env, thread};

const LIMIT: u32 = 10;
const CROWD: usize = 20;

//@ Three steps with gaps between them.
fn look_then_write(r: &mut Connection, key: &str, together: &Barrier) -> RedisResult<bool> {
    let count: Option<u32> = r.get(key)?;
    let count = count.unwrap_or(0);
    //@ The barrier waits until all 20 threads have looked.
    together.wait(); // the unlucky moment: everybody has looked, nobody has written
    if count >= LIMIT {
        return Ok(false);
    }
    //@ Everybody writes the same number, 1.
    let () = r.set_ex(key, count + 1, 60)?;
    Ok(true)
}

fn one_step(r: &mut Connection, key: &str, together: &Barrier) -> RedisResult<bool> {
    //@ One step inside Redis. Each thread gets its own number.
    let count: u32 = r.incr(key, 1)?; // Redis adds and answers in one step
    together.wait();
    if count == 1 {
        //@ The first one of the minute gives the counter an end.
        let () = r.expire(key, 60)?;
    }
    Ok(count <= LIMIT)
}

type Rule = fn(&mut Connection, &str, &Barrier) -> RedisResult<bool>;

fn crowd(client: &Client, name: &str, rule: Rule) -> RedisResult<()> {
    let together = Barrier::new(CROWD);
    let connections = (0..CROWD).map(|_| client.get_connection()).collect::<RedisResult<Vec<_>>>()?;
    let answers: Vec<bool> = thread::scope(|scope| {
        let team: Vec<_> = connections.into_iter().map(|mut r| scope.spawn({
            let together = &together;
            move || rule(&mut r, name, together)
        })).collect();
        team.into_iter().map(|t| t.join().expect("a thread stopped")).collect::<RedisResult<_>>()
    })?;
    let allowed = answers.iter().filter(|&&ok| ok).count();
    let counter: u32 = client.get_connection()?.get(name)?;
    println!("{name:16} allowed {allowed:2} of {CROWD}, the counter in Redis says {counter}");
    Ok(())
}

fn main() -> RedisResult<()> {
    let client = Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?;
    crowd(&client, "look then write", look_then_write)?;
    crowd(&client, "one step", one_step)
}
