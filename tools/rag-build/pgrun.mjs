// Runs SQL examples in PGlite (PostgreSQL 19 in WebAssembly) with pgvector, the same engine the pages load in the
// browser (assets/pgvlab.js). Reads JSON [{ setup, src }] on stdin, prints JSON [{ out: [...] , pg, vec }] on stdout.
// Each job gets a fresh public schema. Used by rgkit.pg() and rgkit.pglab() at build time.
import { createRequire } from 'node:module';
import { PGlite } from '@electric-sql/pglite';
import { vector } from '@electric-sql/pglite-pgvector';

const require = createRequire(import.meta.url);
const PGV = require('../../assets/pgvlab.js');
let input = '';
for await (const c of process.stdin) input += c;
const jobs = JSON.parse(input);
const db = await PGlite.create({ extensions: { vector } });
await db.exec('CREATE EXTENSION vector');
const vec = (await db.query("SELECT extversion FROM pg_extension WHERE extname = 'vector'")).rows[0].extversion;
const pg = (await db.query('SHOW server_version')).rows[0].server_version;
const res = [];
for (const j of jobs) {
  await PGV.fresh(db);
  const setup = j.setup ? await PGV.runStatements(db, PGV.split(j.setup)) : [];
  const bad = setup.find(r => r.err);
  if (bad) { res.push({ setupError: bad.err + '\n' + bad.sql }); continue; }
  res.push({ out: await PGV.runStatements(db, PGV.split(j.src)), pg, vec });
}
await db.close();
process.stdout.write(JSON.stringify(res));
