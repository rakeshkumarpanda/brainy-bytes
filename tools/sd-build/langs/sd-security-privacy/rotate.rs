// Changing a database login while three copies of a service keep working. The two logins share the same rights.
use postgres::{Client, Config, Error, NoTls};
use std::cell::RefCell;
use std::env;

fn config() -> Result<Config, Error> {
    env::var("SD_PG_DSN").unwrap_or("host=127.0.0.1 user=postgres dbname=postgres".into()).parse()
}

fn connect_as(user: &str) -> Result<Client, Error> {
    //@ The test server asks for no password, but it does refuse a login that is not allowed.
    config()?.user(user).connect(NoTls)
}

fn number(c: &mut Client, sql: &str) -> Result<i64, Error> {
    Ok(c.query_one(sql, &[])?.get(0))
}

fn login_allowed(admin: &mut Client, name: &str, yes: bool) -> Result<(), Error> {
    //@ In place of a new password we allow or forbid the login. The effect is the same.
    admin.batch_execute(&format!("ALTER ROLE {name} {}", if yes { "LOGIN" } else { "NOLOGIN" }))
}

struct Copy<'a> {
    store: &'a RefCell<String>, // the place that hands out the secret
    user: String,
}

impl<'a> Copy<'a> {
    fn new(store: &'a RefCell<String>) -> Copy<'a> {
        Copy { store, user: store.borrow().clone() }
    }

    fn reload(&mut self) {
        self.user = self.store.borrow().clone(); // read the secret again
    }

    fn works(&self) -> bool {
        connect_as(&self.user).and_then(|mut c| number(&mut c, "SELECT count(*) FROM orders")).is_ok_and(|n| n == 2)
    }
}

fn failures(copies: &[Copy]) -> usize {
    copies.iter().filter(|c| !c.works()).count()
}

fn change(admin: &mut Client, overlap: bool) -> Result<usize, Error> {
    login_allowed(admin, "shop_a", true)?;
    login_allowed(admin, "shop_b", false)?;
    let store = RefCell::new("shop_a".to_string());
    let mut copies = [Copy::new(&store), Copy::new(&store), Copy::new(&store)];
    let mut failed = 0;
    //@ The new one is made valid first.
    login_allowed(admin, "shop_b", true)?; // 1. the new login works
    store.replace("shop_b".to_string()); // 2. the store hands it out
    if !overlap {
        //@ In a hurry: the old one ends before the copies have looked.
        login_allowed(admin, "shop_a", false)?;
    }
    //@ The copies notice at different times.
    for i in 0..copies.len() {
        failed += failures(&copies);
        copies[i].reload(); // 3. the copies notice one after another
    }
    if overlap {
        //@ With patience: it ends when nobody uses it.
        login_allowed(admin, "shop_a", false)?; // 4. only now the old login ends
    }
    Ok(failed + failures(&copies))
}

fn main() -> Result<(), Error> {
    let mut admin = config()?.connect(NoTls)?;
    admin.batch_execute("CREATE TABLE orders (id int); INSERT INTO orders VALUES (1), (2)")?;
    //@ The rights belong to a role that nobody can log in with.
    admin.batch_execute("CREATE ROLE shop_rights NOLOGIN; GRANT SELECT ON orders TO shop_rights")?;
    for name in ["shop_a", "shop_b"] {
        //@ Two logins get the same rights through it.
        admin.batch_execute(&format!("CREATE ROLE {name} NOLOGIN IN ROLE shop_rights"))?;
    }

    println!("old login ends at once:      failed requests: {} of 12", change(&mut admin, false)?);
    println!("old login ends when unused:  failed requests: {} of 12", change(&mut admin, true)?);

    login_allowed(&mut admin, "shop_a", true)?;
    let mut old = connect_as("shop_a")?;
    login_allowed(&mut admin, "shop_a", false)?;
    //@ A login check happens only at the start of a connection.
    println!("a connection that was open before still reads: {} orders", number(&mut old, "SELECT count(*) FROM orders")?);
    //@ The administrator ends what is still open and waits up to 5 seconds for each.
    let ended = "SELECT count(pg_terminate_backend(pid, 5000)) FROM pg_stat_activity WHERE usename = 'shop_a'";
    println!("connections ended by the administrator: {}", number(&mut admin, ended)?);
    match old.batch_execute("SELECT 1") {
        Ok(()) => println!("the old connection still works"),
        Err(_) => println!("now the old connection is closed, too"),
    }
    admin.batch_execute("DROP OWNED BY shop_rights; DROP ROLE shop_a, shop_b, shop_rights")
}
