//@note The method copy_in opens a COPY, and the rows are written into it as lines of text. The shop runs in a thread with two connections of its own. Atomic numbers count the sales and carry the sign to stop, since both threads use them.
// A large customer moves from the shared database into one of its own, while people go on working.
use postgres::{Client, Config, GenericClient, NoTls, Transaction};
use std::io::Write;
use std::sync::atomic::{AtomicBool, AtomicI64, Ordering::SeqCst};
use std::time::{Duration, Instant};
use std::{env, error::Error, thread};

type Problem = Box<dyn Error + Send + Sync>;
type Res<T> = Result<T, Problem>;

const TABLE: &str = "CREATE TABLE item (tenant_id int, id int, stock int, PRIMARY KEY (tenant_id, id))";
const SELL: &str = "UPDATE item SET stock = stock - 1 WHERE tenant_id = 2 AND id = $1";
static STOP: AtomicBool = AtomicBool::new(false);
static SOLD: AtomicI64 = AtomicI64::new(0);

struct Item {
    tenant: i32,
    id: i32,
    stock: i32,
}

fn connect(database: Option<&str>) -> Res<Client> {
    let mut config: Config = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into()).parse()?;
    if let Some(name) = database {
        config.dbname(name);
    }
    Ok(config.connect(NoTls)?)
}

fn copy_in(db: &mut impl GenericClient, items: &[Item]) -> Res<()> {
    let mut out = db.copy_in("COPY item FROM STDIN")?;
    for Item { tenant, id, stock } in items {
        writeln!(out, "{tenant}\t{id}\t{stock}")?;
    }
    out.finish()?;
    Ok(())
}

fn items(rows: Vec<postgres::Row>) -> Vec<Item> {
    rows.iter().map(|row| Item { tenant: row.get(0), id: row.get(1), stock: row.get(2) }).collect()
}

/// The application: it sells one piece after another, and it returns the time of the slowest sale.
fn shop() -> Res<Duration> {
    let (mut a, mut b) = (connect(None)?, connect(Some("own_house"))?);
    let (mut n, mut slowest) = (0, Duration::ZERO);
    while !STOP.load(SeqCst) {
        n = n % 20_000 + 1;
        let start = Instant::now();
        let mut sale = a.transaction()?; // FOR SHARE: nobody can move the home during this sale
        //@ Each sale holds the address of the customer while it runs. Many sales can do this at the same time.
        let place: String = sale.query_one("SELECT place FROM home WHERE tenant_id = 2 FOR SHARE", &[])?.get(0);
        if place == "shared" {
            sale.execute(SELL, &[&n])?;
        }
        sale.commit()?;
        if place == "own" {
            b.execute(SELL, &[&n])?;
        }
        SOLD.fetch_add(1, SeqCst);
        slowest = slowest.max(start.elapsed());
    }
    Ok(slowest)
}

/// Bring every touched row to its present state.
fn catch_up(source: &mut Transaction, new: &mut Client) -> Res<usize> {
    //@ Take the slips and remove them. Those of sales that are still running are not visible yet and come in the next round.
    let touched = source.query("DELETE FROM touched WHERE tenant_id = 2 RETURNING id", &[])?;
    let ids: Vec<i32> = touched.iter().map(|row| row.get(0)).collect();
    let rows = source.query("SELECT * FROM item WHERE tenant_id = 2 AND id = ANY($1)", &[&ids])?;
    let mut target = new.transaction()?;
    target.execute("DELETE FROM item WHERE tenant_id = 2 AND id = ANY($1)", &[&ids])?;
    copy_in(&mut target, &items(rows))?;
    target.commit()?;
    Ok(ids.len())
}

fn sums(db: &mut impl GenericClient) -> Res<(i64, i64, String)> {
    //@ Number, sum and a fingerprint of all rows.
    let sql = "SELECT count(*), sum(stock), sum(hashint8(id::bigint * 1000 + stock))::text FROM item WHERE tenant_id = 2";
    let row = db.query_one(sql, &[])?;
    Ok((row.get(0), row.get(1), row.get(2)))
}

fn main() -> Res<()> {
    let mut old = connect(None)?;
    old.batch_execute("DROP DATABASE IF EXISTS own_house WITH (FORCE)")?;
    old.batch_execute("CREATE DATABASE own_house")?;
    let mut new = connect(Some("own_house"))?;
    old.batch_execute(TABLE)?;
    new.batch_execute(TABLE)?;
    old.batch_execute(
        "
        INSERT INTO item SELECT t, n, 100 FROM generate_series(1, 3) t, generate_series(1, 20000) n;
        CREATE TABLE home (tenant_id int PRIMARY KEY, place text NOT NULL);
        INSERT INTO home VALUES (1, 'shared'), (2, 'shared'), (3, 'shared');
        CREATE TABLE touched (seq bigint GENERATED ALWAYS AS IDENTITY, tenant_id int, id int);
        CREATE FUNCTION note() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN INSERT INTO touched (tenant_id, id) VALUES (COALESCE(NEW.tenant_id, OLD.tenant_id), COALESCE(NEW.id, OLD.id)); RETURN NULL; END $$;
        //@ The slips. They are written from the start, before the first row is copied.
        CREATE TRIGGER note AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION note();
        ",
    )?;

    let worker = thread::spawn(shop);
    let (mut last, mut copied) = (0, 0);
    // 1. copy in small pieces
    loop {
        //@ Small pieces with a cursor, as in the chapter on API styles.
        let rows = items(old.query("SELECT * FROM item WHERE tenant_id = 2 AND id > $1 ORDER BY id LIMIT 2000", &[&last])?);
        let Some(end) = rows.last() else { break };
        copy_in(&mut new, &rows)?;
        (last, copied) = (end.id, copied + rows.len());
        thread::sleep(Duration::from_millis(50));
    }
    println!("1 copied {},{:03} rows, and meanwhile the shop went on selling: {}", copied / 1000, copied % 1000, SOLD.load(SeqCst) > 100);

    // 2. catch up until almost nothing is left
    let (mut rounds, mut rest) = (0, usize::MAX);
    while rest > 20 && rounds < 50 {
        let mut tx = old.transaction()?;
        rest = catch_up(&mut tx, &mut new)?;
        tx.commit()?;
        rounds += 1;
    }
    println!("2 caught up, the rest is small: {}", rounds < 50);

    let mut tx = old.transaction()?; // 3. close the door for a moment
    //@ The locked door. It waits until all running sales are finished, and new ones wait outside.
    tx.execute("SELECT 1 FROM home WHERE tenant_id = 2 FOR UPDATE", &[])?;
    catch_up(&mut tx, &mut new)?;
    let equal = sums(&mut tx)? == sums(&mut new)?;
    println!("3 both sides equal: {equal}");
    //@ Only equal sides allow the switch. Otherwise the door opens again at the old place.
    if equal {
        tx.execute("UPDATE home SET place = 'own' WHERE tenant_id = 2", &[])?;
    }
    tx.commit()?;

    let before = SOLD.load(SeqCst);
    thread::sleep(Duration::from_millis(500));
    STOP.store(true, SeqCst);
    let slowest = worker.join().map_err(|_| "the shop has crashed")??;
    let sold = SOLD.load(SeqCst);
    println!("4 the shop sells in the new house: {}", sold > before);
    println!("  sold pieces missing in the books: {}", sold - (2_000_000 - sums(&mut new)?.1));
    println!("  slowest sale under half a second: {}", slowest < Duration::from_millis(500));
    let others: i64 = old.query_one("SELECT count(*) FROM item WHERE tenant_id <> 2", &[])?.get(0);
    println!("  the other customers did not move: {others} rows");
    println!("5 days later, remove the old copy:  {} rows", old.execute("DELETE FROM item WHERE tenant_id = 2", &[])?);
    new.close()?;
    old.batch_execute("DROP DATABASE own_house WITH (FORCE)")?;
    Ok(())
}
