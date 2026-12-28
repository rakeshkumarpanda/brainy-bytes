//@note The package pg turns the plan into a tree of objects. The function walk visits a step and then calls itself for the steps below it.
// The planner chooses by estimates. We give it old statistics, look at its guess, then refresh them.
import pg from "pg";

type Step = {
  "Node Type": string; "Relation Name"?: string; "Plan Rows": number; "Actual Rows": number; "Actual Loops": number;
  "Shared Hit Blocks": number; "Shared Read Blocks": number; Plans?: Step[];
};

const db = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await db.connect();
await db.query("SET max_parallel_workers_per_gather = 0");
await db.query("CREATE TABLE customer (id bigint PRIMARY KEY, name text)");
await db.query("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 50000) AS n");
//@ autovacuum_enabled = false also stops the automatic ANALYZE for this table. Never do this on a real system without a reason.
await db.query("CREATE TABLE job (id bigint PRIMARY KEY, customer_id bigint, state text) WITH (autovacuum_enabled = false)");
await db.query("CREATE INDEX job_state ON job (state)");
await db.query("INSERT INTO job SELECT n, n % 50000 + 1, 'done' FROM generate_series(1, 200000) AS n");
await db.query("ANALYZE customer");
//@ At this moment every job is done, and the statistics say so.
await db.query("ANALYZE job");                                   // statistics: every job is done
//@ Now 60,000 jobs are waiting, and the statistics do not know it.
await db.query("UPDATE job SET state = 'waiting' WHERE id <= 60000");      // then the world changes

const query = "SELECT count(c.name) FROM job j JOIN customer c ON c.id = j.customer_id WHERE j.state = 'waiting'";
const show = (n: number, width: number) => n.toLocaleString("en-US").padStart(width);

//@ The program walks through the plan, which is a tree of steps.
function walk(step: Step, depth = 0): void {
  const pages = step["Shared Hit Blocks"] + step["Shared Read Blocks"];
  const name = step["Node Type"] + (step["Relation Name"] ? " on " + step["Relation Name"] : "");
  if (depth > 0) {
    const guessed = show(step["Plan Rows"], 6), got = show(step["Actual Rows"] * step["Actual Loops"], 6);
    console.log(`  ${("  ".repeat(depth) + name).padEnd(34)} guessed ${guessed} rows, got ${got}, pages ${show(pages, 7)}`);
  }
  for (const child of step.Plans ?? []) walk(child, depth + 1);
}

for (const label of ["old statistics", "after ANALYZE job"]) {
  console.log(label);
  const answer = await db.query("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query);
  walk(answer.rows[0]["QUERY PLAN"][0].Plan);
  //@ Refresh the statistics after the first round, then ask again.
  await db.query("ANALYZE job");
}
await db.end();
