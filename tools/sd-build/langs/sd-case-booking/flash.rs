//@note The forty workers are threads, each with a connection of its own. An atomic number says who is the next buyer, so no buyer is served twice by mistake.
// A flash sale: 5,000 people, 100 phones, one real Redis. First the careless way, then one script that cannot be interrupted.
use redis::streams::StreamRangeReply;
use redis::{Client, Commands, Connection, RedisResult, Script};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::{env, thread};

const TAKE: &str = "
//@ One phone for each person, also when somebody presses twice.
if redis.call('SISMEMBER', KEYS[2], ARGV[1]) == 1 then return 'already' end
//@ Look at the stock.
if tonumber(redis.call('GET', KEYS[1])) < 1 then return 'sold out' end
//@ Lower it. Nobody can have come between these two lines.
redis.call('DECR', KEYS[1])
redis.call('SADD', KEYS[2], ARGV[1])
//@ The order is safe in the stream before the buyer hears yes.
redis.call('XADD', KEYS[3], '*', 'buyer', ARGV[1])
return 'yes'
";

fn careless(r: &mut Connection, buyer: &str) -> RedisResult<String> {
    //@ The careless way: two commands, and a gap between them.
    // others look at the same moment
    if r.get::<_, i64>("stock")? > 0 {
        let _: i64 = r.decr("stock", 1)?;
        let _: String = r.xadd("orders", "*", &[("buyer", buyer)])?;
        return Ok("yes".into());
    }
    Ok("sold out".into())
}

fn script(r: &mut Connection, buyer: &str) -> RedisResult<String> {
    Script::new(TAKE).key("stock").key("buyers").key("orders").arg(buyer).invoke(r)
}

type Way = fn(&mut Connection, &str) -> RedisResult<String>;

fn sale(redis: &Client, way: Way, buyers: &[String]) -> RedisResult<Vec<String>> {
    let mut r = redis.get_connection()?;
    let _: () = r.flushall()?;
    let _: () = r.set("stock", 100)?;
    let next = AtomicUsize::new(0);
    let worker = || {
        let mut r = redis.get_connection()?;
        let mut answers = Vec::new();
        while let Some(buyer) = buyers.get(next.fetch_add(1, Ordering::Relaxed)) {
            answers.push(way(&mut r, buyer)?);
        }
        Ok(answers)
    };
    thread::scope(|scope| {
        let crowd: Vec<_> = (0..40).map(|_| scope.spawn(worker)).collect();
        let lists: RedisResult<Vec<_>> = crowd.into_iter().map(|t| t.join().expect("a worker stopped in a panic")).collect();
        Ok(lists?.concat())
    })
}

fn main() -> RedisResult<()> {
    let redis = Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?;
    let mut r = redis.get_connection()?;
    let mut people: Vec<String> = (0..5000).map(|n| format!("p{n}")).collect();
    sale(&redis, careless, &people)?;
    let (sold, stock): (u64, i64) = (r.xlen("orders")?, r.get("stock")?);
    println!("careless: more than 100 phones sold? {}   stock below zero? {}", sold > 100, stock < 0);

    people.extend_from_within(..300); // 300 people press twice
    let answers = sale(&redis, script, &people)?;
    let count = |text: &str| answers.iter().filter(|a| *a == text).count();
    let (sold, stock, buyers): (u64, i64, u64) = (r.xlen("orders")?, r.get("stock")?, r.scard("buyers")?);
    println!("script:   sold {sold}   stock {stock}   answers: yes {}, sold out {}   different buyers {buyers}", count("yes"), count("sold out"));
    let somebody: String = r.srandmember("buyers")?;
    println!("asked again: {}", script(&mut r, &somebody)?);

    let orders: StreamRangeReply = r.xrange_count("orders", "-", "+", 1)?;
    let first: String = orders.ids[0].get("buyer").unwrap_or_default();
    println!("the first order waits in the stream: {} and {sold} orders are ready for the workers", first.starts_with('p'));
    Ok(())
}
