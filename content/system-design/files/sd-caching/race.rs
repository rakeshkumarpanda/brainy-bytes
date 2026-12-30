// 2.2 Caching patterns and failures
// Program "race" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add rand redis in it.
// Save the file as src/main.rs and run it with cargo run.

// The stale set. A slow reader puts an old price into the cache after the writer has deleted it.
// We play the unlucky order step by step on a real Redis, first without and then with a lease.
use redis::{Commands, Connection, ExistenceCheck, RedisResult, Script, SetExpiry, SetOptions};

// Store the value only if the token from our own miss is still there. Redis runs a script without interruption.
const SET_WITH_LEASE: &str = "
if redis.call('GET', KEYS[2]) == ARGV[1] then
  redis.call('SET', KEYS[1], ARGV[2], 'EX', 60)
  redis.call('DEL', KEYS[2])
  return 1
end
return 0
";

fn cached(r: &mut Connection) -> RedisResult<String> {
    let price: Option<String> = r.get("price")?;
    Ok(price.unwrap_or("None".into()))
}

fn play(r: &mut Connection, with_lease: bool) -> RedisResult<()> {
    let () = r.del(&["price", "price:lease"])?;
    let mut database_price = 450;
    let token = format!("{:032x}", rand::random::<u128>());
    println!("reader: looks in the cache and finds {}", cached(r)?);
    if with_lease {
        let only_first = SetOptions::default().conditional_set(ExistenceCheck::NX).with_expiration(SetExpiry::EX(10));
        let () = r.set_options("price:lease", &token, only_first)?;
    }
    let seen = database_price;
    println!("reader: reads {seen} from the database and is then held up");
    database_price = 500;
    let () = r.del(&["price", "price:lease"])?;
    println!("writer: sets the price to 500 and deletes the copy");
    if with_lease {
        let stored: bool = Script::new(SET_WITH_LEASE).key("price").key("price:lease").arg(&token).arg(seen).invoke(r)?;
        println!("reader: wants to store {seen} -> {}", if stored { "stored" } else { "refused, the token is gone" });
    } else {
        let () = r.set_ex("price", seen, 60)?;
        println!("reader: stores {seen}");
    }
    println!("result: cache {} database {database_price}", cached(r)?);
    Ok(())
}

fn main() -> RedisResult<()> {
    let url = std::env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let mut r = redis::Client::open(url)?.get_connection()?;
    println!("without a lease");
    play(&mut r, false)?;
    println!("with a lease");
    play(&mut r, true)
}
