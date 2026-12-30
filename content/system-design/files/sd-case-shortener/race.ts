// 8.1 URL shortener and pastebin
// Program "race" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install pg.
// Run it with node race.ts (Node.js 22.18 or newer).

// Two servers throw the same code at the same moment. First without a rule in the database, then with one.
import pg from "pg";

const DATABASE = process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres";
const one = new pg.Client(DATABASE), two = new pg.Client(DATABASE);
await Promise.all([one.connect(), two.connect()]);

async function isFree(db: pg.Client, code: string): Promise<boolean> {
  const found = await db.query("SELECT 1 FROM link WHERE code = $1", [code]);
  return found.rowCount === 0;
}

await one.query("CREATE TABLE link (code text NOT NULL, target text NOT NULL, owner text NOT NULL)");
console.log("look first, then write");
const freeOne = await isFree(one, "aZ3kQ7x"), freeTwo = await isFree(two, "aZ3kQ7x");
console.log("  server 1 sees it free:", freeOne, "  server 2 sees it free:", freeTwo);
await one.query("INSERT INTO link VALUES ('aZ3kQ7x', 'https://cats.example', 'asha')");
await two.query("INSERT INTO link VALUES ('aZ3kQ7x', 'https://dogs.example', 'ben')");
console.log("  rows with this code:", (await one.query("SELECT code FROM link")).rowCount);

await one.query("TRUNCATE link");
await one.query("ALTER TABLE link ADD PRIMARY KEY (code)");
const CLAIM = "INSERT INTO link VALUES ($1, $2, $3) ON CONFLICT (code) DO NOTHING RETURNING code";

async function shorten(db: pg.Client, codes: string[], target: string, owner: string): Promise<[string, number]> {
  for (const [i, code] of codes.entries()) {
    const claimed = await db.query(CLAIM, [code, target, owner]);
    if (claimed.rowCount === 1) return [code, i + 1];
  }
  throw new Error("every code was taken");
}

console.log("write, and let the key decide");
console.log("  asha gets", ...(await shorten(one, ["aZ3kQ7x"], "https://cats.example", "asha")), "try");
console.log("  ben gets ", ...(await shorten(two, ["aZ3kQ7x", "m08TfWc"], "https://dogs.example", "ben")), "tries");
const links = await one.query<{ code: string; target: string; owner: string }>("SELECT code, target, owner FROM link ORDER BY owner");
for (const row of links.rows) console.log("  row:", row.code, row.target, row.owner);

await one.end();
await two.end();
