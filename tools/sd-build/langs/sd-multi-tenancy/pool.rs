//@note One client of the crate postgres plays the pool. A transaction that is dropped without a commit is rolled back, so the setting disappears in any case. The crate deadpool-postgres gives back a connection as the last request left it, unless you choose the recycling method Clean.
// A connection is used by one request after another. What does the second one find there?
use postgres::{Client, Error, GenericClient, NoTls};
use std::env;

const COUNT: &str = "SELECT count(*), min(tenant_id) FROM invoice";
const EXPLAIN: &str = "EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF, BUFFERS) SELECT sum(sum) FROM invoice";

fn connect() -> Result<Client, Error> {
    Client::connect(&env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into()), NoTls)
}

fn count(db: &mut impl GenericClient) -> Result<String, Error> {
    let row = db.query_one(COUNT, &[])?;
    let (number, tenant): (i64, Option<i32>) = (row.get(0), row.get(1));
    Ok(format!("({number}, {})", tenant.map_or("None".into(), |tenant| tenant.to_string())))
}

fn careless(shared: &mut Client, tenant: Option<u32>) -> Result<String, Error> {
    // a bug: some path forgets to set it
    if let Some(tenant) = tenant {
        //@ The careless way. The next request inherits it.
        shared.batch_execute(&format!("SET app.tenant = '{tenant}'"))?; // stays until the connection is closed
    }
    count(shared)
}

fn set_tenant(db: &mut impl GenericClient, tenant: u32) -> Result<(), Error> {
    db.execute("SELECT set_config('app.tenant', $1, true)", &[&tenant.to_string()])?;
    Ok(())
}

fn careful(shared: &mut Client, tenant: Option<u32>) -> Result<String, Error> {
    let mut tx = shared.transaction()?;
    if let Some(tenant) = tenant {
        //@ The careful way. The end of the transaction takes it away, also after an error.
        set_tenant(&mut tx, tenant)?;
    }
    count(&mut tx) // the setting ends with the transaction
}

fn plan(shared: &mut Client) -> Result<String, Error> {
    let mut tx = shared.transaction()?;
    set_tenant(&mut tx, 7)?;
    let lines: Vec<String> = tx.query(EXPLAIN, &[])?.iter().map(|row| row.get(0)).collect();
    let first = |word: &str| lines.iter().find(|line| line.contains(word)).map_or("", String::as_str);
    //@ We count pages and not milliseconds, because pages are the same on every machine.
    let parts = first("Buffers").split_whitespace().filter_map(|part| part.split_once('='));
    let pages: u32 = parts.filter(|(kind, _)| ["hit", "read"].contains(kind)).filter_map(|(_, number)| number.parse::<u32>().ok()).sum();
    let scan = first("Scan").replace("->", "");
    let scan = scan.split(" on ").next().unwrap_or("").split(" (").next().unwrap_or("").trim();
    Ok(format!("{scan} {pages} pages of 8 KB"))
}

fn main() -> Result<(), Error> {
    let mut admin = connect()?;
    admin.batch_execute(
        "
        CREATE ROLE pool_app;
        CREATE TABLE invoice (tenant_id int, id int, sum int);
        INSERT INTO invoice SELECT n % 500 + 1, n, n % 90 FROM generate_series(1, 200000) n;
        ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
        CREATE POLICY own ON invoice USING (tenant_id = NULLIF(current_setting('app.tenant', true), '')::int);
        GRANT SELECT ON invoice TO pool_app;
        ANALYZE invoice;
        ",
    )?;
    let mut shared = connect()?; // the one connection of our small pool
    shared.batch_execute("SET ROLE pool_app")?;
    println!("careless, request of tenant 7:        {}", careless(&mut shared, Some(7))?);
    println!("careless, next request forgets it:    {} <- rows of tenant 7", careless(&mut shared, None)?);
    shared.batch_execute("RESET app.tenant")?;
    println!("careful, request of tenant 7:         {}", careful(&mut shared, Some(7))?);
    println!("careful, next request forgets it:     {}", careful(&mut shared, None)?);

    println!("without an index:                     {}", plan(&mut shared)?);
    //@ The tenant comes first, because every query has it.
    admin.batch_execute("CREATE INDEX ON invoice (tenant_id, id)")?;
    admin.batch_execute("VACUUM ANALYZE invoice")?;
    println!("with an index that begins with tenant: {}", plan(&mut shared)?);
    shared.close()?;
    admin.batch_execute("DROP OWNED BY pool_app; DROP ROLE pool_app")
}
