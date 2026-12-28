//@note The package pg sends all rows in one INSERT: two lists go to Postgres, and unnest turns them into rows. For COPY there is the extra package pg-copy-streams. The plan arrives as JSON, and pg turns it into an object by itself.
//@varies JavaScript has no random numbers with a seed, so a small generator makes the texts, and they are others than those of Python. The table can be a few pages larger or smaller. The number of pages with the index stays near 62.
// 60,000 product texts in a real Postgres. How many pages of 8 KB must be read to find one word?
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const random = mulberry32(5);
const vocabulary = ["lum", "tor", "vek", "san", "mil", "dra", "pon", "kel", "bri", "zug"]
  .flatMap((a) => ["a", "io", "en", "ur", "ix", "ola", "eth", "und", "ist", "ay"].map((b) => a + b));
const texts = Array.from({ length: 60_000 }, (_, i) => {
  const words = Array.from({ length: 25 }, () => vocabulary[Math.floor(random() * 100)]);
  //@ Every thousandth product sells teapots, in the plural.
  if (i % 1000 === 7) words.push("teapots");            // 60 of them sell teapots
  return words.join(" ");
});
await db.query("CREATE TABLE product (id int PRIMARY KEY, text text)");
await db.query("INSERT INTO product SELECT * FROM unnest($1::int[], $2::text[])", [[...texts.keys()], texts]);
//@ The words are computed by Postgres for each new or changed row. Nobody can forget it.
await db.query("ALTER TABLE product ADD COLUMN words tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED");
await db.query("VACUUM FULL ANALYZE product");

type Step = { "Node Type": string; "Actual Rows": number; "Shared Hit Blocks": number; "Shared Read Blocks": number; Plans?: Step[] };

async function explain(title: string, query: string): Promise<void> {
  const answer = await db.query("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query);
  const plan: Step = answer.rows[0]["QUERY PLAN"][0].Plan;
  let deepest = plan;                                   // the step that finds the rows
  while (deepest.Plans) deepest = deepest.Plans[0];
  //@ Pages found in memory plus pages asked from the disk.
  const pages = plan["Shared Hit Blocks"] + plan["Shared Read Blocks"];
  console.log(`${title.padEnd(28)} rows ${String(plan["Actual Rows"]).padStart(3)}   pages read ${String(pages).padStart(5)}   ${deepest["Node Type"]}`);
}

await db.query("SET max_parallel_workers_per_gather = 0");
//@ A plain search inside the text.
await explain("LIKE '%teapot%'", "SELECT id FROM product WHERE text LIKE '%teapot%'");
const MATCH = "SELECT id FROM product WHERE words @@ to_tsquery('english', 'teapot')";
await explain("word match, no index", MATCH);
//@ The inverted index.
await db.query("CREATE INDEX product_words ON product USING gin (words)");
await db.query("ANALYZE product");
await explain("word match, inverted index", MATCH);

//@ What the English analyzer makes of a sentence.
const analyzed = await db.query("SELECT to_tsvector('english', 'The runners were running past two Teapots') AS words");
console.log(analyzed.rows[0].words);
const fits = await db.query(`SELECT to_tsvector('english', 'red red red scarf') @@ to_tsquery('english', 'red & teapot') AS both,
                                    to_tsvector('english', 'a red teapot') @@ phraseto_tsquery('english', 'teapot red') AS phrase`);
console.log(fits.rows[0].both, fits.rows[0].phrase);
await db.end();
