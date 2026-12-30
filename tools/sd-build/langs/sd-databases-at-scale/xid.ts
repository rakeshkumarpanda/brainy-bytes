import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE note (id int, text text) WITH (autovacuum_enabled = off)");
await db.query("INSERT INTO note VALUES (1, 'old and never changed')");

/** The first value of the first row. */
async function one<T>(sql: string): Promise<T> {
  return (await db.query({ text: sql, rowMode: "array" })).rows[0][0];
}

async function ages(what: string): Promise<void> {
  //@ xmin is a hidden column: the number of the transaction that wrote this version. age() counts how many came after it.
  const row = await one<number>("SELECT age(xmin) FROM note WHERE id = 1");
  //@ All rows of this table with older numbers are guaranteed to be frozen.
  const table = await one<number>("SELECT age(relfrozenxid) FROM pg_class WHERE relname = 'note'");
  console.log(`${what.padEnd(34)} age of the row ${String(row).padStart(6)}   age of the table ${String(table).padStart(6)}`);
}

await ages("just written");
//@ Every insert is a transaction of its own and uses up one number.
for (let i = 0; i < 5000; i++) await db.query("INSERT INTO note VALUES (2, 'another transaction')");
await ages("5,000 transactions later");
await db.query("DELETE FROM note WHERE id = 2");
await db.query("VACUUM note");
await ages("after an ordinary VACUUM");
//@ Mark everything that everybody can see, now and not later.
await db.query("VACUUM (FREEZE) note");
await ages("after VACUUM (FREEZE)");
//@ The oldest table decides about the whole database.
const left = await one<boolean>("SELECT min(2147483648 - age(datfrozenxid)) > 2000000000 FROM pg_database");
console.log("more than two billion numbers left in this database:", left);
await db.end();
