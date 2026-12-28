//@note A Redis connection that listens cannot do anything else, so every listening service has a second one and a thread. The thread first subscribes and then sends a sign through a channel, so no sleep is needed at the start. Arc and Mutex share the map between the thread and the checks.
// Taking a right back: a version number for each user, pushed to every service, so that tokens stay checkable without questions.
use base64::{Engine, prelude::BASE64_URL_SAFE_NO_PAD};
use hmac::{Hmac, KeyInit, Mac};
use redis::{Client, Commands, Connection, RedisResult};
use serde::{Deserialize, Serialize};
use sha2::Sha256;
use std::collections::HashMap;
use std::sync::{Arc, Mutex, PoisonError, mpsc};
use std::{env, error::Error, thread, time::Duration};

type Res<T> = Result<T, Box<dyn Error>>;

const KEY: &[u8] = b"only for this example";
const TTL: u32 = 600;

#[derive(Serialize, Deserialize)]
struct Claims {
    sub: String,
    ver: u32,
    exp: u32,
}

#[derive(Serialize, Deserialize)]
struct News {
    user: String,
    ver: u32,
}

fn seal(body: &str) -> Hmac<Sha256> {
    Hmac::<Sha256>::new_from_slice(KEY).expect("a key of any length is fine").chain_update(body)
}

// made by the login server
fn token(r: &mut Connection, user: &str, now: u32) -> Res<String> {
    //@ The present version goes into the token when it is made.
    let ver: Option<u32> = r.get(format!("ver:{user}"))?;
    let claims = Claims { sub: user.into(), ver: ver.unwrap_or(1), exp: now + TTL };
    let body = BASE64_URL_SAFE_NO_PAD.encode(serde_json::to_vec(&claims)?);
    let seal = hex::encode(seal(&body).finalize().into_bytes());
    Ok(format!("{body}.{seal}"))
}

fn revoke(r: &mut Connection, user: &str, now: u32) -> Res<()> {
    let _: bool = r.set_nx(format!("ver:{user}"), 1)?;
    let ver = r.incr(format!("ver:{user}"), 1)?;
    //@ For services that start later. After the end of the last old token the entry is no longer needed.
    r.zadd::<_, _, _, ()>("revoked", user, now + TTL)?; // after that time all old tokens are dead anyway
    r.publish::<_, _, ()>("revoked", serde_json::to_string(&News { user: user.into(), ver })?)?;
    Ok(())
}

type Versions = Arc<Mutex<HashMap<String, u32>>>;

fn learn(least: &Versions, News { user, ver }: News) {
    let mut least = least.lock().unwrap_or_else(PoisonError::into_inner);
    let known = least.entry(user).or_insert(0);
    //@ Messages can come twice or in the wrong order. The larger number wins.
    *known = ver.max(*known);
}

fn hear(mut line: Connection, least: &Versions, ready: mpsc::Sender<()>) -> Res<()> {
    let mut bus = line.as_pubsub();
    bus.subscribe("revoked")?;
    ready.send(())?;
    loop {
        let text: String = bus.get_message()?.get_payload()?;
        learn(least, serde_json::from_str(&text)?);
    }
}

#[derive(Default)]
struct Service {
    least: Versions,
}

impl Service {
    fn listening(redis: &Client, r: &mut Connection) -> Res<Self> {
        let (service, line) = (Self::default(), redis.get_connection()?);
        let (ready, wait) = mpsc::channel();
        let least = service.least.clone();
        thread::spawn(move || {
            if let Err(problem) = hear(line, &least, ready) {
                eprintln!("{problem}");
            }
        });
        //@ The other way round, a message between loading and listening would be lost.
        wait.recv()?; // first listen, then load, so that nothing falls between
        let users: Vec<String> = r.zrange("revoked", 0, -1)?;
        for user in users {
            let ver = r.get(format!("ver:{user}"))?;
            learn(&service.least, News { user, ver });
        }
        Ok(service)
    }

    fn check(&self, token: &str, now: u32) -> &'static str {
        let (body, seen) = token.split_once('.').unwrap_or((token, ""));
        if seal(body).verify_slice(&hex::decode(seen).unwrap_or_default()).is_err() {
            return "401 seal";
        }
        let text = BASE64_URL_SAFE_NO_PAD.decode(body).unwrap_or_default();
        let Ok(c) = serde_json::from_slice::<Claims>(&text) else { return "401 not a token" };
        if now >= c.exp {
            return "401 too old";
        }
        let least = self.least.lock().unwrap_or_else(PoisonError::into_inner);
        //@ The whole check: one look into a map.
        if c.ver < least.get(&c.sub).copied().unwrap_or(0) {
            return "401 taken back"; // a look into local memory, no question over the network
        }
        "200"
    }
}

fn main() -> Res<()> {
    let redis = Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?;
    let mut r = redis.get_connection()?;
    let (deaf, orders) = (Service::default(), Service::listening(&redis, &mut r)?);
    let (asha, ben) = (token(&mut r, "asha", 0)?, token(&mut r, "ben", 0)?);
    println!("minute 0   deaf: {} | listening: {}", deaf.check(&asha, 0), orders.check(&asha, 0));
    revoke(&mut r, "asha", 60)?;
    thread::sleep(Duration::from_millis(200));
    println!("minute 1   Asha is dismissed. deaf: {} | listening: {} | ben: {}", deaf.check(&asha, 61), orders.check(&asha, 61), orders.check(&ben, 61));
    let late = Service::listening(&redis, &mut r)?;
    println!("a service that starts now: {}", late.check(&asha, 62));
    let fresh = token(&mut r, "asha", 120)?;
    println!("minute 2   she is hired again, new token: {} | the old one: {}", orders.check(&fresh, 121), orders.check(&asha, 121));
    println!("minute 10  the old one is dead anyway. deaf: {}", deaf.check(&asha, 600));
    let forgotten: RedisResult<u32> = r.zrembyscore("revoked", "-inf", 720);
    println!("entries that can be forgotten at minute 12: {}", forgotten?);
    Ok(())
}
