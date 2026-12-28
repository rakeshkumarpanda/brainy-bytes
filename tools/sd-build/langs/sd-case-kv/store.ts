//@note Each machine is this same file, started again with its name as an argument, so the six are real processes with memory of their own. A machine works in one thread. While it waits for another machine with await, it can answer other questions, so no lock is needed.
// A small key value store: six real processes, three copies, two confirmations. We kill machines and look at what is lost.
import { type ChildProcess, spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { appendFileSync, existsSync, fsyncSync, mkdtempSync, openSync, readFileSync } from "node:fs";
import http from "node:http";
import { type AddressInfo, createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { json } from "node:stream/consumers";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { crc32 } from "node:zlib";

const N = 3, W = 2, R = 2, NAMES = ["A", "B", "C", "D", "E", "F"];

type Version = [seen: string[], value: string[]];              // the names of all versions behind it, and the value
type Note = { owner: string; key: string; versions: Version[] };
type Question = { key?: string; for?: string; versions?: Version[]; hints?: boolean; value?: string[]; context?: string[]; strict?: boolean };
type Stored = { ok: boolean; stored: string[] };
type Ports = Record<string, number>;

/** One message to one machine, null if nobody answers. */
async function call<T>(port: number, path: string, question: Question = {}): Promise<T | null> {
  try {
    const answer = await fetch(`http://127.0.0.1:${port}${path}`, { method: "POST", body: JSON.stringify(question), signal: AbortSignal.timeout(3000) });
    return await answer.json() as T;
  } catch {
    return null;
  }
}

/** Throws away every version that another one already knows. */
function merge(versions: Version[]): Version[] {
  const out = new Map<string, Version>();
  for (const version of versions) {
    const [seen] = version;
    //@ A version is old if another one has seen everything that it has seen, and more.
    const isOld = versions.some(([other]) => other.length > seen.length && seen.every((name) => other.includes(name)));
    if (!isOld) out.set(JSON.stringify(version), version);
  }
  return [...out.values()].sort((a, b) => (a[1].join() < b[1].join() ? -1 : 1));
}

function runMachine(me: string, ports: Ports, folder: string): void {
  const path = join(folder, me + ".log");
  const data = new Map<string, Version[]>(), hints = new Map<string, Note[]>();

  function take(note: Note): void {
    if (note.owner === me) {
      data.set(note.key, merge([...(data.get(note.key) ?? []), ...note.versions]));
    } else {
      //@ The note: for whom, which key, which versions.
      hints.set(note.owner, [...(hints.get(note.owner) ?? []), note]);           // kept apart for its real owner
    }
  }

  //@ After a kill the diary on the disk is read again.
  const old = existsSync(path) ? readFileSync(path, "utf8").split("\n") : [];
  for (const line of old) if (line) take(JSON.parse(line));
  const diary = openSync(path, "a");

  function keep(note: Note): void {
    take(note);
    appendFileSync(diary, JSON.stringify(note) + "\n");
    //@ The value is forced to the disk before the machine says yes.
    fsyncSync(diary);                                          // only now may we say yes
  }

  async function deliver(): Promise<string[]> {                // give the kept copies to owners that are back
    const done: string[] = [];
    for (const [owner, notes] of hints) {
      const answers = [];
      for (const { key, versions } of notes) answers.push(await call(ports[owner], "/copy", { key, versions }));
      if (answers.includes(null)) continue;
      //@ A note is thrown away only after the owner has confirmed it.
      hints.delete(owner);
      done.push(`${me} gives ${notes.length} to ${owner}`);
    }
    return done;
  }

  async function put(key: string, homes: string[], others: string[], q: Question): Promise<Stored> {
    //@ The new version lists what the customer had seen, and adds its own name.
    const version: Version = [[...(q.context ?? []), me + randomUUID()], q.value ?? []];
    const stored: string[] = [], versions = [version];
    for (const home of homes) {
      if (await call(ports[home], "/copy", { key, versions })) {
        stored.push(home);
        continue;
      }
      //@ Strict: a silent home is not replaced.
      if (q.strict) continue;
      while (others.length > 0) {                              // the owner is silent: the next machine keeps it with a note
        const other = others.shift()!;
        if (!await call(ports[other], "/copy", { key, versions, for: home })) continue;
        stored.push(`${other} for ${home}`);
        break;
      }
    }
    return { ok: stored.length >= W, stored };
  }

  async function answer(path: string, q: Question): Promise<unknown> {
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
    const replies: Version[][] = [];
    for (const name of walk) {
      //@ The first two machines on the walk that answer.
      if (replies.length === R) break;
      const versions = await call<Version[]>(ports[name], "/look", { key, hints: true });
      if (versions) replies.push(versions);
    }
    return merge(replies.flat());
  }

  http.createServer(async (request, response) => {
    response.end(JSON.stringify(await answer(request.url!, await json(request) as Question)));
  }).listen(ports[me], "127.0.0.1");
}

async function freePort(): Promise<number> {
  const server = createServer().listen(0, "127.0.0.1");
  await once(server, "listening");
  const { port } = server.address() as AddressInfo;
  server.close();
  return port;
}

async function main(): Promise<void> {
  const ports: Ports = {}, machines: Record<string, ChildProcess> = {};
  for (const name of NAMES) ports[name] = await freePort();
  const folder = mkdtempSync(join(tmpdir(), "store-"));

  async function start(name: string): Promise<void> {
    machines[name] = spawn(process.execPath, [fileURLToPath(import.meta.url), name, JSON.stringify(ports), folder], { stdio: "inherit" });
    while (await call(ports[name], "/look") === null) await sleep(50);
  }

  async function kill(name: string): Promise<void> {
    //@ A hard kill. The process cannot save anything any more.
    machines[name].kill("SIGKILL");
    await once(machines[name], "exit");
  }

  try {
    for (const name of NAMES) await start(name);
    const key = "cart:mia";
    const homes = (await call<string[]>(ports.A, "/homes", { key }))!;
    const front = NAMES.find((name) => !homes.includes(name))!;            // we always talk to a machine that will not be killed
    const put = async (value: string[], more: Question = {}) => JSON.stringify(await call<Stored>(ports[front], "/put", { key, value, ...more }));
    const get = async () => (await call<Version[]>(ports[front], "/get", { key }))!;
    const values = (versions: Version[]) => versions.map(([, value]) => value);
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
    //@ The union, with the packet of everything the shop had seen.
    const union = [...new Set(both.flatMap(([, value]) => value))].sort(), seen = [...new Set(both.flatMap(([names]) => names))];
    console.log("put the union:       ", await put(union, { context: seen }));
    console.log("get:                 ", values(await get()));

    await start(homes[0]);
    await start(homes[1]);
    console.log(`\n${homes[0]} and ${homes[1]} are back`);
    const look = async () => {
      const held: string[] = [];
      for (const name of homes) held.push(`${name}: ${JSON.stringify(values((await call<Version[]>(ports[name], "/look", { key }))!))}`);
      return `{${held.join(", ")}}`;
    };
    console.log("what the homes hold: ", await look());
    const deliveries: string[] = [];
    for (const name of NAMES) deliveries.push(...(await call<string[]>(ports[name], "/deliver"))!);
    console.log("delivery:            ", deliveries);
    console.log("what the homes hold: ", await look());
  } finally {
    for (const machine of Object.values(machines)) machine.kill("SIGKILL");
  }
}

const [, , me, ports, folder] = process.argv;
if (me) runMachine(me, JSON.parse(ports), folder);             // this process is one of the six machines
else await main();
