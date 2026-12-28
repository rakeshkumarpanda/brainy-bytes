//@note The library is async-graphql. It makes the schema from the Rust types: an Option may be missing, everything else is always there. A loader of its own exists too, but here it is written out. Tokio does not tell when a round is over, so flush waits one millisecond before it loads. The loader of the library does the same.
//@varies async-graphql puts the unknown field into other words.
// One GraphQL query on a real Postgres, first with the naive way to load authors, then with a DataLoader.
use async_graphql::{Context, EmptyMutation, EmptySubscription, Error, Object, Request, Response, Result, Schema, SimpleObject};
use std::collections::HashMap;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::{env, mem, time::Duration};
use tokio::{sync::oneshot, time::sleep};
use tokio_postgres::{Client, NoTls, Row, types::ToSql};

struct Database {
    client: Client,
    log: Mutex<Vec<String>>,
}

fn open<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

impl Database {
    // every query of this program goes through here
    async fn ask(&self, sql: &str, value: &(dyn ToSql + Sync)) -> Result<Vec<Row>, tokio_postgres::Error> {
        open(&self.log).push(sql.to_string());
        self.client.query(sql, &[value]).await
    }

    async fn authors_by_id(&self, ids: &[i32]) -> Result<HashMap<i32, Author>, tokio_postgres::Error> {
        //@ One query for many keys.
        let rows = self.ask("SELECT id, name FROM author WHERE id = ANY($1)", &ids).await?;
        //@ SQL promises no order, so the answers are sorted by their key. A missing author is simply not in the map.
        Ok(rows.iter().map(|row| (row.get(0), Author { id: row.get(0), name: row.get(1) })).collect())
    }
}

//@ The catalogue. A type that is not an Option can never be missing.
#[derive(Clone, SimpleObject)]
struct Author {
    id: i32,
    name: String,
}

/// Collects the keys of one moment and loads them all with one call.
#[derive(Clone)]
struct DataLoader {
    db: Arc<Database>,
    waiting: Arc<Mutex<HashMap<i32, Vec<oneshot::Sender<Option<Author>>>>>>,
}

impl DataLoader {
    async fn load(&self, id: i32) -> Result<Option<Author>> {
        //@ A place for the answer, handed out before the answer exists.
        let (place, answer) = oneshot::channel();
        let first = {
            let mut waiting = open(&self.waiting);
            waiting.entry(id).or_default().push(place);
            waiting.len() == 1
        };
        if first {
            //@ Do not load now. Run flush when everybody in this round has asked.
            tokio::spawn(self.clone().flush());
        }
        answer.await.map_err(|_| Error::new("the authors could not be loaded"))
    }

    async fn flush(self) {
        sleep(Duration::from_millis(1)).await; // the others ask in this time
        let batch = mem::take(&mut *open(&self.waiting));
        let ids: Vec<i32> = batch.keys().copied().collect();
        if let Ok(found) = self.db.authors_by_id(&ids).await {
            for (id, places) in batch {
                for place in places {
                    //@ Each waiting field gets its own value.
                    let _ = place.send(found.get(&id).cloned());
                }
            }
        }
    }
}

struct Book {
    id: i32,
    title: String,
    author_id: i32,
}

#[Object]
impl Book {
    async fn id(&self) -> i32 {
        self.id
    }

    async fn title(&self) -> &str {
        &self.title
    }

    //@ A resolver: it runs only when the query names this field.
    async fn author(&self, ctx: &Context<'_>) -> Result<Option<Author>> {
        match ctx.data_opt::<DataLoader>() {
            Some(loader) => loader.load(self.author_id).await,
            None => Ok(ctx.data::<Arc<Database>>()?.authors_by_id(&[self.author_id]).await?.remove(&self.author_id)),
        }
    }

    // an Option around a Result: a price that failed becomes null, and the rest of the book stays
    async fn price(&self) -> Option<Result<i32>> {
        if self.id == 2 {
            //@ The price of book 2 cannot be found.
            return Some(Err("the price service is down".into()));
        }
        Some(Ok(100 + self.id))
    }
}

struct Query;

#[Object]
impl Query {
    async fn books(&self, ctx: &Context<'_>, #[graphql(default = 10)] first: i64) -> Result<Vec<Book>> {
        let db = ctx.data::<Arc<Database>>()?;
        let rows = db.ask("SELECT id, title, author_id FROM book ORDER BY id LIMIT $1", &first).await?;
        Ok(rows.iter().map(|row| Book { id: row.get(0), title: row.get(1), author_id: row.get(2) }).collect())
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres".into());
    let (client, connection) = tokio_postgres::connect(&dsn, NoTls).await?;
    tokio::spawn(connection);
    client
        .batch_execute(
            "CREATE TABLE author (id int PRIMARY KEY, name text);
             CREATE TABLE book (id int PRIMARY KEY, title text, author_id int REFERENCES author);
             INSERT INTO author SELECT g, 'Author ' || g FROM generate_series(1, 20) g;
             INSERT INTO book SELECT g, 'Book ' || g, g % 20 + 1 FROM generate_series(1, 100) g",
        )
        .await?;
    let db = Arc::new(Database { client, log: Mutex::default() });
    let schema = Schema::build(Query, EmptyMutation, EmptySubscription).data(db.clone()).finish();

    let show = async |name: &str, query: &str, batched: bool| -> Response {
        open(&db.log).clear();
        let mut request = Request::new(query);
        if batched {
            request = request.data(DataLoader { db: db.clone(), waiting: Arc::default() });
        }
        let result = schema.execute(request).await;
        println!("{name}: {} queries at the database", open(&db.log).len());
        result
    };

    let list = "{ books(first: 50) { title author { name } } }";
    show("one by one", list, false).await;
    show("DataLoader", list, true).await;
    show("titles only", "{ books(first: 50) { title } }", false).await;
    println!("{}", open(&db.log).last().map_or("", String::as_str));
    println!();
    let half = show("small query", "{ books(first: 2) { title price author { name } } }", true).await;
    println!("{}", serde_json::to_string(&half.data)?);
    for error in &half.errors {
        println!("errors: {} {}", error.message, serde_json::to_string(&error.path)?);
    }
    let wrong = show("wrong field", "{ books { colour } }", false).await;
    println!("errors: {} | data: {}", wrong.errors[0].message, wrong.data);
    Ok(())
}
