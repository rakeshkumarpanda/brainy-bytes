// 8.11 Design a distributed key value store
// Program "store" in JavaScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node store.js (Node.js 22 or newer).

// A small key value store: six real processes, three copies, two confirmations. We kill machines and look at what is lost.
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { appendFileSync, existsSync, fsyncSync, mkdtempSync, openSync, readFileSync } from "node:fs";
import http from "node:http";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { json } from "node:stream/consumers";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { crc32 } from "node:zlib";

const N = 3, W = 2, R = 2, NAMES = ["A", "B", "C", "D", "E", "F"];

/** One message to one machine, null if nobody answers. */
async function call(port, path, question = {}) {
  try {
    const answer = await fetch(`http://127.0.0.1:${port}${path}`, { method: "POST", body: JSON.stringify(question), signal: AbortSignal.timeout(3000) });
    return await answer.json();
  } catch {
    return null;
  }
}

/** Throws away every version that another one already knows. */
function merge(versions) {
  const out = new Map();
  for (const version of versions) {
    const [seen] = version;
    const isOld = versions.some(([other]) => other.length > seen.length && seen.every((name) => other.includes(name)));
    if (!isOld) out.set(JSON.stringify(version), version);
  }
  return [...out.values()].sort((a, b) => (a[1].join() < b[1].join() ? -1 : 1));
}

function runMachine(me, ports, folder) {
  const path = join(folder, me + ".log");
  const data = new Map(), hints = new Map();

  function take(note) {
    if (note.owner === me) {
      data.set(note.key, merge([...(data.get(note.key) ?? []), ...note.versions]));
    } else {
      hints.set(note.owner, [...(hints.get(note.owner) ?? []), note]);           // kept apart for its real owner
    }
  }

  const old = existsSync(path) ? readFileSync(path, "utf8").split("\n") : [];
  for (const line of old) if (line) take(JSON.parse(line));
  const diary = openSync(path, "a");

  function keep(note) {
    take(note);
    appendFileSync(diary, JSON.stringify(note) + "\n");
    fsyncSync(diary);                                          // only now may we say yes
  }

  async function deliver() {                // give the kept copies to owners that are back
    const done = [];
    for (const [owner, notes] of hints) {
      const answers = [];
      for (const { key, versions } of notes) answers.push(await call(ports[owner], "/copy", { key, versions }));
      if (answers.includes(null)) continue;
      hints.delete(owner);
      done.push(`${me} gives ${notes.length} to ${owner}`);
    }
    return done;
  }

  async function put(key, homes, others, q) {
    const version = [[...(q.context ?? []), me + randomUUID()], q.value ?? []];
    const stored = [], versions = [version];
    for (const home of homes) {
      if (await call(ports[home], "/copy", { key, versions })) {
        stored.push(home);
        continue;
      }
      if (q.strict) continue;
      while (others.length > 0) {                              // the owner is silent: the next machine keeps it with a note
        const other = others.shift();
        if (!await call(ports[other], "/copy", { key, versions, for: home })) continue;
        stored.push(`${other} for ${home}`);
        break;
      }
    }
    return { ok: stored.length >= W, stored };
  }

  async function answer(path, q) {
    const key = q.key ?? "";
    if (path === "/copy") {
      keep({ owner: q.for ?? me, key, versions: q.versions ?? [] });
      return { ok: true };
    }
    if (path === "/look") {
      const mine = data.get(key) ?? [];
      const kept = [...hints.values()].flat().filter((note) => note.key === key).flatMap((note) => note.versions);
      return q.hints ? merge([...mine, ...kept]) : mine;
    }
    if (path === "/deliver") return deliver();
    const start = crc32(key) % NAMES.length;                   // here every machine has one piece of the ring
    const walk = [...NAMES.slice(start), ...NAMES.slice(0, start)];
    if (path === "/homes") return walk.slice(0, N);
    if (path === "/put") return put(key, walk.slice(0, N), walk.slice(N), q);
    const replies = [];
    for (const name of walk) {
      if (replies.length === R) break;
      const versions = await call(ports[name], "/look", { key, hints: true });
      if (versions) replies.push(versions);
    }
    return merge(replies.flat());
  }

  http.createServer(async (request, response) => {
    response.end(JSON.stringify(await answer(request.url, await json(request) )));
  }).listen(ports[me], "127.0.0.1");
}

async function freePort() {
  const server = createServer().listen(0, "127.0.0.1");
  await once(server, "listening");
  const { port } = server.address();
  server.close();
  return port;
}

async function main() {
  const ports = {}, machines = {};
  for (const name of NAMES) ports[name] = await freePort();
  const folder = mkdtempSync(join(tmpdir(), "store-"));

  async function start(name) {
    machines[name] = spawn(process.execPath, [fileURLToPath(import.meta.url), name, JSON.stringify(ports), folder], { stdio: "inherit" });
    while (await call(ports[name], "/look") === null) await sleep(50);
  }

  async function kill(name) {
    machines[name].kill("SIGKILL");
    await once(machines[name], "exit");
  }

  try {
    for (const name of NAMES) await start(name);
    const key = "cart:mia";
    const homes = await call(ports.A, "/homes", { key });
    const front = NAMES.find((name) => !homes.includes(name));            // we always talk to a machine that will not be killed
    const put = async (value, more = {}) => JSON.stringify(await call(ports[front], "/put", { key, value, ...more }));
    const get = async () => (await call(ports[front], "/get", { key }));
    const values = (versions) => versions.map(([, value]) => value);
    console.log("homes of", key, "are", homes, "and we talk to", front);
    console.log("put tea:             ", await put(["tea"]));
    const [[context]] = await get();

    await kill(homes[0]);
    await kill(homes[1]);
    console.log(`\n${homes[0]} and ${homes[1]} are killed`);
    console.log("strict put:          ", await put(["tea", "salt"], { context, strict: true }));
    console.log("put tea and milk:    ", await put(["tea", "milk"], { context }));
    const both = await get();
    console.log("get:                 ", values(both));
    const union = [...new Set(both.flatMap(([, value]) => value))].sort(), seen = [...new Set(both.flatMap(([names]) => names))];
    console.log("put the union:       ", await put(union, { context: seen }));
    console.log("get:                 ", values(await get()));

    await start(homes[0]);
    await start(homes[1]);
    console.log(`\n${homes[0]} and ${homes[1]} are back`);
    const look = async () => {
      const held = [];
      for (const name of homes) held.push(`${name}: ${JSON.stringify(values(await call(ports[name], "/look", { key })))}`);
      return `{${held.join(", ")}}`;
    };
    console.log("what the homes hold: ", await look());
    const deliveries = [];
    for (const name of NAMES) deliveries.push(...await call(ports[name], "/deliver"));
    console.log("delivery:            ", deliveries);
    console.log("what the homes hold: ", await look());
  } finally {
    for (const machine of Object.values(machines)) machine.kill("SIGKILL");
  }
}

const [, , me, ports, folder] = process.argv;
if (me) runMachine(me, JSON.parse(ports), folder);             // this process is one of the six machines
else await main();
