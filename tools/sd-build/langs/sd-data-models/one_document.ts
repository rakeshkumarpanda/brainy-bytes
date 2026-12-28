//@note The package pg turns a column of the type jsonb into an object. The program wants to show the text as Postgres writes it, so it asks for doc::text.
// The same profile stored as rows in four tables and as one JSON document. We count pages and compare a change.
import pg from "pg";

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
const people = 20000;
//@ Five jobs, two schools and three links for each person.
const parts = { job: 5, school: 2, link: 3 };

await db.query("CREATE TABLE person (id bigint PRIMARY KEY, name text)");
await db.query("INSERT INTO person SELECT n, 'person ' || n FROM generate_series(1, $1::int) n", [people]);
for (const [part, many] of Object.entries(parts)) {
  await db.query(`CREATE TABLE ${part} (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, person_id bigint, label text)`);
  // written in the order of time, so the rows of one person end up in different pages
  await db.query(`INSERT INTO ${part} (person_id, label) SELECT p, '${part} ' || k || ' at company ' || p % 100
                  FROM generate_series(1, $1::int) k, generate_series(1, $2::int) p`, [many, people]);
  //@ The foreign keys have an index, so the comparison is fair.
  await db.query(`CREATE INDEX ON ${part} (person_id)`);
}
await db.query("CREATE TABLE profile (id bigint PRIMARY KEY, doc jsonb)");
//@ The same facts, put together into one JSON document for each person.
await db.query(`INSERT INTO profile SELECT p.id, jsonb_build_object('name', p.name,
    'jobs',    (SELECT jsonb_agg(label) FROM job    WHERE person_id = p.id),
    'schools', (SELECT jsonb_agg(label) FROM school WHERE person_id = p.id),
    'links',   (SELECT jsonb_agg(label) FROM link   WHERE person_id = p.id)) FROM person p`);
await db.query("VACUUM ANALYZE");

async function pages(sql: string): Promise<number> {
  //@ We count the pages that the query touched, as in the last chapter.
  const answer = await db.query("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql);
  const top = answer.rows[0]["QUERY PLAN"][0].Plan;
  return top["Shared Hit Blocks"] + top["Shared Read Blocks"];
}

const who = 777;
let tables = await pages(`SELECT * FROM person WHERE id = ${who}`);
for (const part of Object.keys(parts)) tables += await pages(`SELECT label FROM ${part} WHERE person_id = ${who}`);
console.log("whole profile from 4 tables: ", tables, "pages");
console.log("whole profile as a document: ", await pages(`SELECT doc FROM profile WHERE id = ${who}`), "pages");

const { doc } = (await db.query("SELECT doc::text FROM profile WHERE id = $1", [who])).rows[0];
console.log("the document:", doc.slice(0, 88), "...");

await db.query("CREATE TABLE company (id bigint PRIMARY KEY, name text)");
await db.query("INSERT INTO company VALUES (77, 'company 77')");
//@ With a table of companies the name stands in one row.
const a = await db.query("UPDATE company SET name = 'Lotus Labs' WHERE id = 77");
//@ In the documents every copy has to be found and rewritten.
const b = await db.query(`UPDATE profile SET doc = replace(doc::text, 'company 77"', 'Lotus Labs"')::jsonb
                          WHERE doc::text LIKE '%company 77"%'`);
console.log(`rename one company: ${a.rowCount} row in a company table, ${b.rowCount} documents when the name is copied into each profile`);
await db.end();
