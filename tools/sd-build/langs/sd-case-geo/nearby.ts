//@note The package pg has no COPY, so the places travel as four arrays, and unnest turns them into rows. Postgres sends the plan as JSON, and pg turns it into an object by itself. The function mulberry32 is a small random generator with a seed.
//@varies The random places of TypeScript are others than those of Python, so the numbers differ a little and the order of the four ways is the same.
// Half a million places in a real Postgres, and one question: what is within 4 km of me? Four ways to find out.
import pg from "pg";

const LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz";

function geohash(lat: number, lon: number): string {           // 5 letters: 13 cuts of the longitude, 12 of the latitude
  const x = Math.floor((lon + 180) / 360 * 2 ** 13).toString(2).padStart(13, "0");
  const y = Math.floor((lat + 90) / 180 * 2 ** 12).toString(2).padStart(12, "0") + " ";
  let bits = "", out = "";
  for (let i = 0; i < 13; i++) bits += x[i] + y[i];
  for (let i = 0; i < 25; i += 5) out += LETTERS[parseInt(bits.slice(i, i + 5), 2)];
  return out;
}

// A random generator with a seed: the same seed gives the same numbers in every run.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}
const random = mulberry32(5);
const uniform = (low: number, high: number) => low + random() * (high - low);

const db = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
await db.connect();
await db.query("CREATE TABLE place (id int, lat float8, lon float8, cell text)");
for (let start = 0; start < 500_000; start += 50_000) {        // spread over about 1,000 km in each direction
  const ids = Array.from({ length: 50_000 }, (_, i) => start + i);
  const lats = ids.map(() => uniform(10, 19)), lons = ids.map(() => uniform(74, 83));
  const cells = ids.map((_, i) => geohash(lats[i], lons[i]));
  await db.query("INSERT INTO place SELECT * FROM unnest($1::int[], $2::float8[], $3::float8[], $4::text[])", [ids, lats, lons, cells]);
}
//@ An ordinary index on one number.
await db.query("CREATE INDEX by_lat ON place (lat)");
//@ An ordinary index on the geohash text.
await db.query("CREATE INDEX by_cell ON place (cell)");
//@ A tree of boxes for points.
await db.query("CREATE INDEX by_point ON place USING gist (point(lon, lat))");
//@ The exact distance on a globe in kilometres. This is the ruler.
await db.query(`CREATE FUNCTION km(a float8, b float8, c float8, d float8) RETURNS float8 IMMUTABLE LANGUAGE sql AS
  'SELECT 12742 * asin(sqrt(sin(radians(c - a) / 2) ^ 2 + cos(radians(a)) * cos(radians(c)) * sin(radians(d - b) / 2) ^ 2))'`);
await db.query("VACUUM ANALYZE place");

const LAT = 12.97, LON = 77.60, R = 4;
const dlat = R / 111.2;                                        // one degree of latitude is about 111.2 km
const dlon = dlat / 0.9744;                                    // degrees of longitude are narrower here: cos(12.97)
const nine: string[] = [];
for (const i of [-1, 0, 1]) {
  //@ Your cell and its neighbours, found by moving the point by one cell width.
  for (const j of [-1, 0, 1]) nine.push(`'${geohash(LAT + i * 180 / 2 ** 12, LON + j * 360 / 2 ** 13)}'`);
}
// These numbers come from our own program, so they may stand in the text. What a user has typed must be sent as a parameter.
const RING = `km(${LAT}, ${LON}, lat, lon) <= ${R}`;
const STRIP = `lat BETWEEN ${LAT - dlat} AND ${LAT + dlat}`;
const WAYS = {
  "every row": RING,
  "a strip by latitude": `${STRIP} AND ${RING}`,
  "nine geohash cells": `cell IN (${nine}) AND ${RING}`,
  //@ A square around the circle. The ruler then removes the corners.
  "a tree of boxes": `point(lon, lat) <@ box(point(${LON - dlon}, ${LAT - dlat}), point(${LON + dlon}, ${LAT + dlat})) AND ${RING}`,
};

type Plan = { "Actual Loops": number; "Rows Removed by Filter"?: number; "Shared Hit Blocks": number; "Shared Read Blocks": number; Plans?: Plan[] };

/** The rows that the ruler has thrown away, in this step of the plan and in all steps below it. */
function thrown(node: Plan): number {
  const below = (node.Plans ?? []).map(thrown);
  return below.reduce((a, b) => a + b, (node["Rows Removed by Filter"] ?? 0) * node["Actual Loops"]);
}

const show = (n: number, width: number) => Math.round(n).toLocaleString("en-US").padStart(width);

console.log("way                    rows looked at    found    pages read");
for (const [name, where] of Object.entries(WAYS)) {
  const explained = await db.query("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM place WHERE " + where);
  const plan: Plan = explained.rows[0]["QUERY PLAN"][0].Plan;
  const found = (await db.query("SELECT id FROM place WHERE " + where)).rows.length;
  const pages = plan["Shared Hit Blocks"] + plan["Shared Read Blocks"];
  console.log(`${name.padEnd(22)} ${show(found + thrown(plan), 14)}   ${show(found, 6)}   ${show(pages, 11)}`);
}

//@ The same tree can also answer: the nearest three, whatever the distance.
const near = await db.query<{ km: number }>(`SELECT km(${LAT}, ${LON}, lat, lon) AS km FROM place ORDER BY point(lon, lat) <-> point(${LON}, ${LAT}) LIMIT 3`);
console.log("the three nearest:", near.rows.map((row) => `${row.km.toFixed(2)} km`).join(", "));
await db.end();
