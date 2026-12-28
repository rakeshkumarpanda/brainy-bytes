// Changing a database login while three copies of a service keep working. The two logins share the same rights.
import pg from "pg";

const address = new URL(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
const admin = new pg.Client({ connectionString: address.href });
await admin.connect();
await admin.query("CREATE TABLE orders (id int); INSERT INTO orders VALUES (1), (2)");
//@ The rights belong to a role that nobody can log in with.
await admin.query("CREATE ROLE shop_rights NOLOGIN; GRANT SELECT ON orders TO shop_rights");
for (const name of ["shop_a", "shop_b"]) {
  //@ Two logins get the same rights through it.
  await admin.query(`CREATE ROLE ${name} NOLOGIN IN ROLE shop_rights`);
}

async function loginAllowed(name: string, yes: boolean): Promise<void> {
  //@ In place of a new password we allow or forbid the login. The effect is the same.
  await admin.query(`ALTER ROLE ${name} ${yes ? "LOGIN" : "NOLOGIN"}`);
}

async function connectAs(user: string): Promise<pg.Client> {
  const own = new URL(address);
  own.username = user;
  const client = new pg.Client({ connectionString: own.href });
  client.on("error", () => {});                              // a connection that is ended from outside reports it here
  //@ The test server asks for no password, but it does refuse a login that is not allowed.
  await client.connect();
  return client;
}

async function countOrders(client: pg.Client): Promise<number> {
  const { rows } = await client.query("SELECT count(*)::int AS n FROM orders");
  return rows[0].n;
}

type Store = { user: string };

class Copy {
  private store: Store;
  private user: string;

  constructor(store: Store) {
    this.store = store;
    this.user = store.user;
  }

  reload(): void {
    this.user = this.store.user;                             // read the secret again
  }

  async work(): Promise<boolean> {
    try {
      const client = await connectAs(this.user);
      const n = await countOrders(client);
      await client.end();
      return n === 2;
    } catch {
      return false;
    }
  }
}

async function change(overlap: boolean): Promise<number> {
  await loginAllowed("shop_a", true);
  await loginAllowed("shop_b", false);
  const store = { user: "shop_a" };
  const copies = [1, 2, 3].map(() => new Copy(store));
  let failed = 0;

  async function everybodyWorks(): Promise<void> {
    for (const c of copies) if (!(await c.work())) failed++;
  }

  //@ The new one is made valid first.
  await loginAllowed("shop_b", true);                        // 1. the new login works
  store.user = "shop_b";                                     // 2. the store hands it out
  //@ In a hurry: the old one ends before the copies have looked.
  if (!overlap) await loginAllowed("shop_a", false);
  //@ The copies notice at different times.
  for (const copy of copies) {                               // 3. the copies notice one after another
    await everybodyWorks();
    copy.reload();
  }
  //@ With patience: it ends when nobody uses it.
  if (overlap) await loginAllowed("shop_a", false);          // 4. only now the old login ends
  await everybodyWorks();
  return failed;
}

console.log("old login ends at once:      failed requests:", await change(false), "of 12");
console.log("old login ends when unused:  failed requests:", await change(true), "of 12");

await loginAllowed("shop_a", true);
const old = await connectAs("shop_a");
await loginAllowed("shop_a", false);
//@ A login check happens only at the start of a connection.
console.log("a connection that was open before still reads:", await countOrders(old), "orders");
//@ The administrator ends what is still open and waits up to 5 seconds for each.
const ended = await admin.query("SELECT count(pg_terminate_backend(pid, 5000)) FROM pg_stat_activity WHERE usename = 'shop_a'");
console.log("connections ended by the administrator:", ended.rows[0].count);
try {
  await old.query("SELECT 1");
  console.log("the old connection still works");
} catch {
  console.log("now the old connection is closed, too");
}
await admin.query("DROP OWNED BY shop_rights; DROP ROLE shop_a, shop_b, shop_rights");
await admin.end();
