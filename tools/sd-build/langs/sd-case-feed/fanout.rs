//@note A pipe of the crate redis collects the commands and sends them together. The random numbers come from the crate rand, and its function sample chooses different numbers.
//@varies The random numbers of Rust are others than those of Python, so the number of writes differs a little. The mix saves 83 percent of them in place of 84, and the conclusions are the same.
// Three ways to build the same feed, on a real Redis: deliver everything, collect everything, or a mix.
use rand::seq::index::sample;
use rand::{RngExt, SeedableRng, rngs::StdRng};
use redis::{Commands, Connection, RedisResult};
use std::env;

const USERS: usize = 2000;
const STAR: usize = 0;
const PAGE: isize = 20;
const KEEP: isize = 800;

struct Post {
    n: u32,
    author: usize,
}

struct Village {
    follows: Vec<Vec<usize>>,
    followers: Vec<Vec<usize>>,
    posts: Vec<Post>,
}

impl Village {
    fn new(random: &mut StdRng) -> Self {
        let mut follows = vec![vec![]; USERS];
        let mut followers = vec![vec![]; USERS];
        for u in 1..USERS {
            //@ Everybody follows the star and 20 others.
            follows[u] = sample(random, USERS - 1, 20).iter().map(|i| i + 1).filter(|&f| f != u).collect();
            follows[u].push(STAR);
            //@ The other direction, which we need for delivery.
            follows[u].iter().for_each(|&author| followers[author].push(u));
        }
        let posts = (1..=400).map(|n| Post { n, author: if n % 20 == 0 { STAR } else { random.random_range(1..USERS) } }).collect();
        Village { follows, followers, posts }
    }

    /// Save each post in the list of its author. Up to limit followers, put its number into their feeds too.
    fn write(&self, r: &mut Connection, way: &str, limit: usize) -> RedisResult<u32> {
        let (mut done, mut pipe) = (0, redis::pipe());
        for Post { n, author } in &self.posts {
            pipe.zadd(format!("{way}:own:{author}"), n, n).ignore();
            done += 1;
            if self.followers[*author].len() > limit {
                continue;
            }
            for f in &self.followers[*author] {
                let feed = format!("{way}:feed:{f}");
                pipe.zadd(&feed, n, n).ignore();
                //@ Keep only the newest 800 entries of a feed.
                pipe.zremrangebyrank(&feed, 0, -KEEP - 1).ignore();
                done += 1;
            }
        }
        let () = pipe.query(r)?;
        Ok(done)
    }

    /// The feed itself, and the lists of all authors who are not delivered.
    fn read(&self, r: &mut Connection, way: &str, user: usize, limit: usize) -> RedisResult<(Vec<u32>, usize)> {
        let mut keys = Vec::new();
        if limit > 0 {
            keys.push(format!("{way}:feed:{user}"));
        }
        //@ Whoever was not delivered must be collected.
        let missing = self.follows[user].iter().filter(|&&author| self.followers[author].len() > limit);
        keys.extend(missing.map(|author| format!("{way}:own:{author}")));
        let mut found: Vec<u32> = Vec::new();
        for key in &keys {
            let newest: Vec<u32> = r.zrevrange(key, 0, PAGE - 1)?;
            found.extend(newest);
        }
        found.sort_by(|a, b| b.cmp(a));
        found.truncate(PAGE as usize);
        Ok((found, keys.len()))
    }
}

/// Writes 47851 as 47,851.
fn thousands(n: u32) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() -> RedisResult<()> {
    let mut r = redis::Client::open(env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into()))?.get_connection()?;
    let mut random = StdRng::seed_from_u64(7);
    let village = Village::new(&mut random);
    let average = village.followers[1..].iter().map(Vec::len).sum::<usize>() as f64 / (USERS - 1) as f64;
    println!("2,000 people, star has {} followers, the others {average:.0} on average", thousands(village.followers[STAR].len() as u32));
    let by_star = village.posts.iter().filter(|p| p.author == STAR).count();
    println!("{} posts, {by_star} of them by star\n", village.posts.len());

    let readers: Vec<usize> = sample(&mut random, USERS - 1, 300).iter().map(|i| i + 1).collect();
    let mut pages = Vec::new();
    println!("way                       writes   lists looked at for one page");
    //@ A single number, the limit, turns one way into the other.
    for (name, way, limit) in [("deliver everything", "push", usize::MAX), ("collect everything", "pull", 0), ("deliver up to 1,000", "mix", 1000)] {
        let done = village.write(&mut r, way, limit)?;
        let (mut got, mut looks) = (Vec::new(), 0);
        for &user in &readers {
            let (page, lists) = village.read(&mut r, way, user, limit)?;
            got.push(page);
            looks += lists;
        }
        pages.push(got);
        println!("{name:22} {:>9}   {:6.1}", thousands(done), looks as f64 / readers.len() as f64);
    }
    println!("\nall three give every reader the same page: {}", pages[0] == pages[1] && pages[1] == pages[2]);
    Ok(())
}
