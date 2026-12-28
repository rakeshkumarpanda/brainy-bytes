//@note The laptops and the server run in one Node.js process, and every question between them really goes over HTTP. The package pg gives a bigint as text, because it could be too large for a number. Our numbers are small, so one line turns them into numbers.
// Two laptops share a folder. The server keeps blocks by their fingerprint, and a list of files with numbers.
import { createHash, randomBytes } from "node:crypto";
import { once } from "node:events";
import http from "node:http";
import { buffer } from "node:stream/consumers";
import { isDeepStrictEqual } from "node:util";
import pg from "pg";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601"), BLOCK = 4096;
pg.types.setTypeParser(pg.types.builtins.INT8, Number);
const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("CREATE TABLE block (hash text PRIMARY KEY, data bytea NOT NULL)");
await db.query("CREATE TABLE file (path text PRIMARY KEY, number bigint NOT NULL, blocks text[] NOT NULL)");
await db.query("CREATE SEQUENCE journal");

type Bytes = Buffer<ArrayBuffer>;
type Commit = { path: string; blocks: string[]; parent: number };
type Answer = { need?: string[]; number?: number; conflict?: boolean };
type Change = { path: string; number: number; blocks: string[] };

const sha256 = (data: Buffer) => createHash("sha256").update(data).digest("hex");

async function commit({ path, blocks, parent }: Commit): Promise<Answer> {
  //@ Which blocks do we have already. Never ask for a block twice.
  const known = await db.query<{ hash: string }>("SELECT hash FROM block WHERE hash = ANY($1)", [blocks]);
  const have = new Set(known.rows.map((row) => row.hash));
  const need = [...new Set(blocks)].filter((hash) => !have.has(hash));
  //@ The answer that saves the line: only these are missing.
  if (need.length > 0) return { need };
  const { rows } = parent === 0                                // a new file
    ? await db.query<{ number: number }>("INSERT INTO file VALUES ($1, nextval('journal'), $2) ON CONFLICT DO NOTHING RETURNING number", [path, blocks])
    //@ The change is made only if the version is still the one that the laptop began with.
    : await db.query<{ number: number }>("UPDATE file SET blocks = $2, number = nextval('journal') WHERE path = $1 AND number = $3 RETURNING number", [path, blocks, parent]);
  return rows[0] ?? { conflict: true };                        // no row: somebody was faster
}

async function changes(after: number): Promise<Change[]> {
  //@ All that a returning laptop needs: everything after the last number it has seen.
  return (await db.query<Change>("SELECT path, number, blocks FROM file WHERE number > $1 ORDER BY number", [after])).rows;
}

async function handle(path: string, data: Buffer): Promise<Buffer | string> {
  if (path === "/commit") return JSON.stringify(await commit(JSON.parse(String(data))));
  if (path === "/changes") return JSON.stringify(await changes(JSON.parse(String(data))));
  if (path === "/block") {
    await db.query("INSERT INTO block VALUES ($1, $2) ON CONFLICT DO NOTHING", [sha256(data), data]);
    return "{}";
  }
  return (await db.query("SELECT data FROM block WHERE hash = $1", [path.slice("/block/".length)])).rows[0].data;
}

async function call(path: string, body: Bytes | string = ""): Promise<Bytes> {
  const answer = await fetch(`http://127.0.0.1:${PORT}${path}`, { method: "POST", body });
  if (!answer.ok) throw new Error(`${path}: ${answer.status}`);
  return Buffer.from(await answer.arrayBuffer());
}

const ask = async (path: string, question: unknown) => JSON.parse(String(await call(path, JSON.stringify(question))));

class Laptop {
  readonly name: string;
  readonly disk = new Map<string, Bytes>();
  readonly synced = new Map<string, number>();                 // path -> the version that both sides agreed on
  readonly store = new Map<string, Bytes>();                  // hash -> block
  seen = 0;

  constructor(name: string) {
    this.name = name;
  }

  cut(path: string): string[] {
    const data = this.disk.get(path)!, hashes: string[] = [];
    for (let i = 0; i < data.length; i += BLOCK) {
      const part = data.subarray(i, i + BLOCK), hash = sha256(part);
      this.store.set(hash, part);
      hashes.push(hash);
    }
    return hashes;
  }

  async up(path: string): Promise<void> {
    const question: Commit = { path, blocks: this.cut(path), parent: this.synced.get(path) ?? 0 };
    let sent = 0;
    let answer: Answer = await ask("/commit", question);
    while (answer.need) {
      for (const hash of answer.need) {
        await call("/block", this.store.get(hash));
        sent += 1;
      }
      answer = await ask("/commit", question);
    }
    if (answer.conflict) {
      //@ Conflict: keep both. Our own version gets another name.
      const copy = path.replace(".", ` (copy of ${this.name}).`);
      this.disk.set(copy, this.disk.get(path)!);
      this.disk.delete(path);
      console.log(`  ${this.name}: somebody was faster, my version becomes '${copy}'`);
      return this.up(copy);
    }
    this.synced.set(path, answer.number!);
    console.log(`  ${this.name} up   ${path}: ${question.blocks.length} blocks, ${sent} sent, number ${answer.number}`);
  }

  async down(): Promise<void> {
    for (const { path, number, blocks } of await ask("/changes", this.seen) as Change[]) {
      this.seen = number;
      if (this.synced.get(path) === number) continue;
      //@ Fetch only blocks that this laptop does not have, from whatever file they come.
      const missing = [...new Set(blocks)].filter((hash) => !this.store.has(hash));
      for (const hash of missing) this.store.set(hash, await call("/block/" + hash));
      this.disk.set(path, Buffer.concat(blocks.map((hash) => this.store.get(hash)!)));
      this.synced.set(path, number);
      console.log(`  ${this.name} down ${path}: ${missing.length} blocks fetched, number ${number}`);
    }
  }
}

const server = http.createServer((request, response) => {
  buffer(request).then((data) => handle(request.url!, data)).then(
    (answer) => response.end(answer),
    (error) => response.writeHead(500).end(String(error)),
  );
});
await once(server.listen(PORT, "127.0.0.1"), "listening");
const asha = new Laptop("asha"), bela = new Laptop("bela");
const text = randomBytes(40_000);

console.log("a new file");
asha.disk.set("plan.doc", Buffer.from(text));
await asha.up("plan.doc");
await bela.down();
console.log("one word changed");
text.write("hello", 9000);
asha.disk.set("plan.doc", Buffer.from(text));
await asha.up("plan.doc");
await bela.down();
console.log("a copy of the file");
bela.disk.set("old.doc", bela.disk.get("plan.doc")!);
await bela.up("old.doc");
console.log("both change it while they are offline");
asha.disk.set("plan.doc", Buffer.concat([text, Buffer.from("from asha")]));
bela.disk.set("plan.doc", Buffer.concat([text, Buffer.from("from bela")]));
await asha.up("plan.doc");
await bela.up("plan.doc");
await bela.down();
await asha.down();
console.log("  equal:", isDeepStrictEqual(asha.disk, bela.disk), [...asha.disk.keys()].sort());
console.log("one letter put in at the front");
asha.disk.set("plan.doc", Buffer.concat([Buffer.from("X"), asha.disk.get("plan.doc")!]));
await asha.up("plan.doc");
server.close();
await db.end();
