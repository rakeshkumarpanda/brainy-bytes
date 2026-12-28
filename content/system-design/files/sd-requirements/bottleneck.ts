// 1.4 Requirements, availability and scalability
// Program "bottleneck" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node bottleneck.ts (Node.js 22.18 or newer).

// Adding app servers helps until something they share is full. Here they share one database.
const oneApp = 500;            // requests a second one app server can handle
const database = 4_000;        // queries a second the database can handle
const queriesEach = 2;         // queries one request needs

const thousands = (n: number): string => Math.round(n).toLocaleString("en-US");

for (const cacheHit of [0.0, 0.8]) {
  const dbLimit = database / (queriesEach * (1 - cacheHit));      // only cache misses reach the database
  console.log(`cache answers ${cacheHit * 100}% of the queries, so the database allows ${thousands(dbLimit)} requests a second`);
  for (const apps of [1, 2, 4, 8, 16, 32]) {
    const served = Math.min(apps * oneApp, dbLimit);
    const full = apps * oneApp > dbLimit ? "database" : "app servers";
    console.log(`  ${String(apps).padStart(2)} app servers -> ${thousands(served).padStart(6)} requests a second, limited by the ${full}`);
  }
}
