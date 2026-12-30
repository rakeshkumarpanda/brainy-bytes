// 2.2 Caching patterns and failures
// Program "aside" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add postgres redis serde_json in it.
// Save the file as src/main.rs and run it with cargo run.

// Cache-aside on a real Redis in front of a real Postgres. We count every query that reaches the database.
use postgres::NoTls;
use redis::Commands;
use serde_json::{Value, json};
use std::{env, error::Error};

struct Shop {
    cache: redis::Connection,
    db: postgres::Client,
    queries: u32,
}

impl Shop {
    fn product(&mut self, id: i32) -> Result<(Value, &'static str), Box<dyn Error>> {
        let key = format!("product:{id}");
        let text: Option<String> = self.cache.get(&key)?;
        if let Some(text) = text {
            return Ok((serde_json::from_str(&text)?, "hit"));
        }
        self.queries += 1;
        let row = self.db.query_opt("SELECT name, price FROM product WHERE id = $1", &[&id])?;
        let (value, keep) = match row {
            Some(row) => (json!({"name": row.get::<_, String>(0), "price": row.get::<_, i32>(1)}), 60),
            None => (Value::Null, 5),
        };
        let () = self.cache.set_ex(&key, value.to_string(), keep)?;
        Ok((value, "miss"))
    }

    fn set_price(&mut self, id: i32, price: i32) -> Result<(), Box<dyn Error>> {
        self.db.execute("UPDATE product SET price = $1 WHERE id = $2", &[&price, &id])?;
        let () = self.cache.del(format!("product:{id}"))?;
        Ok(())
    }

    fn read(&mut self, ids: &[i32]) -> Result<(), Box<dyn Error>> {
        for &id in ids {
            let (value, from) = self.product(id)?;
            println!("read {id} {value} {from}");
        }
        Ok(())
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let redis_url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let pg = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    let cache = redis::Client::open(redis_url)?.get_connection()?;
    let mut shop = Shop { cache, db: postgres::Client::connect(&pg, NoTls)?, queries: 0 };
    shop.db.batch_execute(
        "CREATE TABLE product (id int PRIMARY KEY, name text, price int);
         INSERT INTO product VALUES (1, 'teapot', 450), (2, 'cup', 120)",
    )?;

    shop.read(&[1, 1, 2, 1])?;
    let seconds: i64 = shop.cache.ttl("product:1")?;
    println!("seconds the copy may still live: {seconds}");
    shop.set_price(1, 500)?;
    println!("price changed in the database, copy deleted");
    shop.read(&[1, 1, 99, 99])?;
    println!("reads: 8, queries at the database: {}", shop.queries);
    Ok(())
}
