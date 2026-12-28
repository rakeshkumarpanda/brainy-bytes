//@note Node runs your code in one thread, and the same accident happens. At every await the other assistant can continue, so the gap lies between two awaits and not between two threads. A Promise that both wait for is the meeting point. The text speaks of line 29, which is the line with UPDATE in this version.
// Two shop assistants sell the same book at the same moment, five times. First the stock is a number in a file,
// then it is a row in Postgres.
import { mkdtemp, readFile, rename, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const path = join(await mkdtemp(join(tmpdir(), "shop-")), "stock.json");

let letGo: (() => void) | null = null;       // wakes the assistant who came first

//@ This is a barrier, a meeting point. The first one waits, and the second one wakes the first. Then both go on.
function bothAreHere(): Promise<void> {
  if (letGo === null) return new Promise((resolve) => { letGo = resolve; });
  letGo();
  letGo = null;
  return Promise.resolve();
}

async function readStock(): Promise<number> {
  return JSON.parse(await readFile(path, "utf8")).stock;
}

async function sellFromFile(name: string): Promise<void> {
  for (let i = 0; i < 5; i++) {
    await bothAreHere();
    //@ Read the whole file and pick the number out of it.
    const stock = await readStock();
    await bothAreHere();
    await writeFile(path + name, JSON.stringify({ stock: stock - 1 }));
    //@ Write the new number. Whoever writes last wins, and the other sale disappears.
    await rename(path + name, path);
  }
}

async function sellFromDatabase(): Promise<void> {
  const db = new pg.Client({ connectionString });
  await db.connect();
  for (let i = 0; i < 5; i++) {
    await bothAreHere();
    //@ We send the change itself, minus one, and not a number that we calculated.
    await db.query("UPDATE book SET stock = stock - 1 WHERE title = 'Dune'");
  }
  await db.end();
}

const twoAssistants = (job: (name: string) => Promise<void>) => Promise.all([job(".first"), job(".second")]);

await writeFile(path, JSON.stringify({ stock: 100 }));
await twoAssistants(sellFromFile);
console.log("file:     10 books sold, stock went from 100 to", await readStock());

const db = new pg.Client({ connectionString });
await db.connect();
await db.query("CREATE TABLE book (title text, stock integer)");
await db.query("INSERT INTO book VALUES ('Dune', 100)");
//@ The same two assistants, the same ten sales, now through the database.
await twoAssistants(sellFromDatabase);
const answer = await db.query("SELECT stock FROM book");
console.log("Postgres: 10 books sold, stock went from 100 to", answer.rows[0].stock);
await db.end();
