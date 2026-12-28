//@note The method simple_query sends any command and answers with messages: a description when there are rows, each row as text, and at the end the number of rows. A transaction that is dropped without a commit is rolled back.
// Row level security on a real Postgres: the database adds the condition on the tenant by itself.
use postgres::SimpleQueryMessage::{CommandComplete, Row, RowDescription};
use postgres::{Client, Error, NoTls};
use std::{env, fmt};

const ALL: &str = "SELECT tenant_id, id, sum FROM invoice ORDER BY 1, 2";
const SETUP: &str = "
    CREATE ROLE rls_owner; CREATE ROLE rls_app; GRANT CREATE ON SCHEMA public TO rls_owner;
    SET ROLE rls_owner;
    //@ The word true means: no error if the setting does not exist. After a transaction it can be an empty text, so NULLIF turns that into NULL.
    CREATE FUNCTION me() RETURNS int STABLE LANGUAGE sql AS $$ SELECT NULLIF(current_setting('app.tenant', true), '')::int $$;
    //@ New rows get the tenant of the request by themselves.
    CREATE TABLE invoice (tenant_id int NOT NULL DEFAULT me(), id int NOT NULL, sum int, PRIMARY KEY (tenant_id, id));
    CREATE TABLE coupon  (code text PRIMARY KEY, tenant_id int NOT NULL DEFAULT me());
    INSERT INTO invoice VALUES (1, 1, 40), (1, 2, 70), (2, 1, 900);
    INSERT INTO coupon VALUES ('SUMMER', 2);
    ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
    ALTER TABLE coupon  ENABLE ROW LEVEL SECURITY;
    //@ USING for what you see, WITH CHECK for what you write.
    CREATE POLICY own ON invoice USING (tenant_id = me()) WITH CHECK (tenant_id = me());
    CREATE POLICY own ON coupon  USING (tenant_id = me()) WITH CHECK (tenant_id = me());
    GRANT SELECT, INSERT, UPDATE, DELETE ON invoice, coupon TO rls_app;
    RESET ROLE;
";

enum Answer {
    Rows(Vec<Vec<String>>),
    Text(String),
}

impl fmt::Display for Answer {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Answer::Rows(rows) => write!(f, "{rows:?}"),
            Answer::Text(text) => write!(f, "{text}"),
        }
    }
}

impl Answer {
    fn len(&self) -> usize {
        if let Answer::Rows(rows) = self { rows.len() } else { 0 }
    }
}

fn request(admin: &mut Client, role: &str, tenant: Option<u32>, sql: &str) -> Result<Answer, Error> {
    let mut tx = admin.transaction()?; // one transaction is one request
    //@ The application never works as a superuser and never as the owner.
    tx.batch_execute(&format!("SET LOCAL ROLE {role}"))?;
    if let Some(tenant) = tenant {
        //@ The glasses for this one transaction.
        tx.execute("SELECT set_config('app.tenant', $1, true)", &[&tenant.to_string()])?; // true: only for this transaction
    }
    let (mut rows, mut changed, mut has_rows) = (vec![], 0, false);
    for message in tx.simple_query(sql)? {
        match message {
            RowDescription(_) => has_rows = true,
            Row(row) => rows.push((0..row.len()).filter_map(|i| row.get(i)).map(String::from).collect()),
            CommandComplete(count) => changed = count,
            _ => {}
        }
    }
    tx.commit()?;
    Ok(if has_rows { Answer::Rows(rows) } else { Answer::Text(format!("{changed} rows changed")) })
}

fn ask(admin: &mut Client, role: &str, tenant: Option<u32>, sql: &str) -> Result<Answer, Error> {
    match request(admin, role, tenant, sql) {
        Err(error) => match error.as_db_error() {
            Some(problem) => Ok(Answer::Text(format!("ERROR {}", problem.message()))),
            None => Err(error),
        },
        answer => answer,
    }
}

fn main() -> Result<(), Error> {
    let dsn = env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into());
    let admin = &mut Client::connect(&dsn, NoTls)?;
    admin.batch_execute(SETUP)?;
    println!("tenant 1 asks for everything: {}", ask(admin, "rls_app", Some(1), ALL)?);
    println!("tenant 2 asks for everything: {}", ask(admin, "rls_app", Some(2), ALL)?);
    println!("no tenant set:                {}", ask(admin, "rls_app", None, ALL)?);
    println!("1 changes invoices of 2:      {}", ask(admin, "rls_app", Some(1), "UPDATE invoice SET sum = 0 WHERE tenant_id = 2")?);
    println!("1 writes a row for 2:         {}", ask(admin, "rls_app", Some(1), "INSERT INTO invoice VALUES (2, 9, 5)")?);
    println!("1 writes without a tenant:    {}", ask(admin, "rls_app", Some(1), "INSERT INTO invoice (id, sum) VALUES (3, 5) RETURNING tenant_id, id")?);
    println!("1 takes a coupon name of 2:   {}", ask(admin, "rls_app", Some(1), "INSERT INTO coupon (code) VALUES ('SUMMER')")?);
    println!("the owner of the table:       {} rows", ask(admin, "rls_owner", Some(1), ALL)?.len());
    //@ Now the policy also counts for the owner of the table.
    admin.batch_execute("ALTER TABLE invoice FORCE ROW LEVEL SECURITY")?;
    println!("the owner after FORCE:        {} rows", ask(admin, "rls_owner", Some(1), ALL)?.len());
    println!("a superuser:                  {} rows", ask(admin, "postgres", Some(1), ALL)?.len());
    admin.batch_execute("CREATE VIEW report AS SELECT * FROM invoice; GRANT SELECT ON report TO rls_app")?;
    println!("a view made by a superuser:   {} rows", ask(admin, "rls_app", Some(1), "SELECT * FROM report")?.len());
    //@ The view uses the rights of the one who asks and not of the one who made it.
    admin.batch_execute("ALTER VIEW report SET (security_invoker = true)")?;
    println!("the view with the rights of the caller: {} rows", ask(admin, "rls_app", Some(1), "SELECT * FROM report")?.len());
    admin.batch_execute("DROP OWNED BY rls_owner, rls_app CASCADE; DROP ROLE rls_owner, rls_app")
}
