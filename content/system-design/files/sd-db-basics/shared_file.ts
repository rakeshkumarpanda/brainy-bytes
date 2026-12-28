// 3.1 Database basics for design
// Program "shared_file" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node shared_file.ts (Node.js 22.18 or newer).

// Two shop assistants sell the same book at the same moment, five times. First the stock is a number in a file,
// then it is a row in Postgres.
import { mkdtemp, readFile, rename, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import pg from "pg";

const connectionString = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const path = join(await mkdtemp(join(tmpdir(), "shop-")), "stock.json");

let letGo: (() => void) | null = null;       // wakes the assistant who came first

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
    const stock = await readStock();
    await bothAreHere();
    await writeFile(path + name, JSON.stringify({ stock: stock - 1 }));
    await rename(path + name, path);
  }
}

async function sellFromDatabase(): Promise<void> {
  const db = new pg.Client({ connectionString });
  await db.connect();
  for (let i = 0; i < 5; i++) {
    await bothAreHere();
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
await twoAssistants(sellFromDatabase);
const answer = await db.query("SELECT stock FROM book");
console.log("Postgres: 10 books sold, stock went from 100 to", answer.rows[0].stock);
await db.end();
