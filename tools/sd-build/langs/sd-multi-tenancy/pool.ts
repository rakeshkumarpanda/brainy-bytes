//@note One client of the package pg plays the pool with one connection. The class pg.Pool gives back a connection exactly as the last request left it, so it has the same danger.
// A connection is used by one request after another. What does the second one find there?
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const admin = new pg.Client({ connectionString });
await admin.connect();
await admin.query(`
  CREATE ROLE pool_app;
  CREATE TABLE invoice (tenant_id int, id int, sum int);
  INSERT INTO invoice SELECT n % 500 + 1, n, n % 90 FROM generate_series(1, 200000) n;
  ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
  CREATE POLICY own ON invoice USING (tenant_id = NULLIF(current_setting('app.tenant', true), '')::int);
  GRANT SELECT ON invoice TO pool_app;
  ANALYZE invoice;
`);
const shared = new pg.Client({ connectionString });                       // the one connection of our small pool
await shared.connect();
await shared.query("SET ROLE pool_app");
const COUNT = "SELECT count(*)::int, min(tenant_id) FROM invoice";

type Row = [count: number, tenant: number | null];

async function count(): Promise<Row> {
  const { rows } = await shared.query<Row>({ text: COUNT, rowMode: "array" });
  return rows[0];
}

async function careless(tenant?: number): Promise<Row> {
  if (tenant) {                                                           // a bug: some path forgets to set it
    //@ The careless way. The next request inherits it.
    await shared.query(`SET app.tenant = '${tenant}'`);                   // stays until the connection is closed
  }
  return count();
}

async function transaction<T>(work: () => Promise<T>): Promise<T> {
  await shared.query("BEGIN");
  try {
    return await work();
  } finally {
    await shared.query("ROLLBACK");                                       // we only read, so there is nothing to keep
  }
}

const setTenant = (tenant: number) => shared.query("SELECT set_config('app.tenant', $1, true)", [String(tenant)]);

function careful(tenant?: number): Promise<Row> {
  return transaction(async () => {
    //@ The careful way. The end of the transaction takes it away, also after an error.
    if (tenant) await setTenant(tenant);
    return count();                                                       // the setting ends with the transaction
  });
}

console.log("careless, request of tenant 7:       ", await careless(7));
console.log("careless, next request forgets it:   ", await careless(), "<- rows of tenant 7");
await shared.query("RESET app.tenant");
console.log("careful, request of tenant 7:        ", await careful(7));
console.log("careful, next request forgets it:    ", await careful());

function plan(): Promise<string> {
  return transaction(async () => {
    await setTenant(7);
    const text = "EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF, BUFFERS) SELECT sum(sum) FROM invoice";
    const { rows } = await shared.query<[string]>({ text, rowMode: "array" });
    const lines = rows.map(([line]) => line);
    //@ We count pages and not milliseconds, because pages are the same on every machine.
    const buffers = lines.find((line) => line.includes("Buffers")) ?? "";
    const pages = [...buffers.matchAll(/(?:hit|read)=(\d+)/g)].reduce((sum, found) => sum + Number(found[1]), 0);
    const scan = lines.find((line) => line.includes("Scan"))?.replace("->", "").split(/ on | \(/)[0].trim();
    return `${scan} ${pages} pages of 8 KB`;
  });
}

console.log("without an index:                    ", await plan());
//@ The tenant comes first, because every query has it.
await admin.query("CREATE INDEX ON invoice (tenant_id, id)");
await admin.query("VACUUM ANALYZE invoice");
console.log("with an index that begins with tenant:", await plan());
await shared.end();
await admin.query("DROP OWNED BY pool_app; DROP ROLE pool_app");
await admin.end();
