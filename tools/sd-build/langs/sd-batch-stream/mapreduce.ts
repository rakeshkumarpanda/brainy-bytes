//@note A worker is this same file, started as a second process with fork. Fork also gives both sides a line for messages. The coordinator does not wait on the lines itself, because Node.js calls its functions when a message arrives.
//@varies The random numbers are others than those of Python, so the words are counted a little differently and the conclusion is the same.
// A small MapReduce with real processes and real files. Two workers die in the middle.
import { type ChildProcess, fork } from "node:child_process";
import { mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { isDeepStrictEqual } from "node:util";
import { crc32 } from "node:zlib";

const REDUCERS = 3, LEASE = 1000;                          // milliseconds until a silent worker counts as dead
type Kind = "map" | "reduce";
type Task = { kind: Kind; nr: number; maps: number };
type Counts = Record<string, number>;

const inOrder = (counts: Counts) => Object.entries(counts).sort(([a], [b]) => (a < b ? -1 : 1));

/** Read one piece of the text and sort its words into one file per reducer. */
function mapTask(home: string, nr: number): void {
  const buckets: Counts[] = Array.from({ length: REDUCERS }, () => ({}));
  for (const word of readFileSync(join(home, `in-${nr}`), "utf8").split(" ")) {
    //@ Every worker computes the same reducer for the same word.
    const bucket = buckets[crc32(word) % REDUCERS];
    bucket[word] = (bucket[word] ?? 0) + 1;                // a combiner: add up at once
  }
  buckets.forEach((bucket, r) => save(home, `mid-${nr}-${r}`, inOrder(bucket)));
}

/** Fetch the own part of every map result, bring equal words together and add them up. */
//@ It gets the same bucket from every map task.
function reduceTask(home: string, r: number, maps: number): void {
  const total: Counts = {};
  for (let nr = 0; nr < maps; nr++) {
    const part: [string, number][] = JSON.parse(readFileSync(join(home, `mid-${nr}-${r}`), "utf8"));
    for (const [word, n] of part) total[word] = (total[word] ?? 0) + n;
  }
  save(home, `out-${r}`, inOrder(total));
}

function save(home: string, name: string, data: unknown): void {
  const part = join(home, `${name}.${process.pid}`);
  writeFileSync(part, JSON.stringify(data));
  //@ The temporary file becomes the real one in a single step.
  renameSync(part, join(home, name));                      // the finished file appears in one moment
}

function worker(home: string, diesAt: number): void {
  let done = 0;
  process.on("message", ({ kind, nr, maps }: Task) => {
    //@ The worker has taken a task and dies.
    if (done === diesAt) process.exit(1);                  // took a task and says nothing any more
    if (kind === "map") mapTask(home, nr);
    else reduceTask(home, nr, maps);
    done += 1;
    process.send?.({ kind, nr });
    process.send?.("give me work");
  });
  process.send?.("give me work");
}

async function coordinator(home: string, maps: number, deaths: Record<number, number>): Promise<number> {
  const waiting: ChildProcess[] = [], workers: ChildProcess[] = [];
  let state = new Map<number, number>(), kind: Kind = "map", again = 0;    // 0 = free, a time = given out, not there = done
  for (let name = 0; name < 4; name++) {
    const child = fork(import.meta.filename, [home, String(deaths[name] ?? -1)]);
    child.on("message", (message: "give me work" | Task) => {
      if (message === "give me work") waiting.push(child);
      else if (message.kind === kind) state.delete(message.nr);            // a second answer for the same task does no harm
    });
    //@ When a worker dies we hear nothing here. Its task runs into the time limit, as with a machine that is only silent.
    workers.push(child);
  }
  //@ The second phase begins only when the first is complete.
  for (const [phase, count] of [["map", maps], ["reduce", REDUCERS]] as const) {
    kind = phase;
    state = new Map(Array.from({ length: count }, (_, nr) => [nr, 0]));
    while (state.size > 0) {
      //@ Free are new tasks and those that were given out too long ago.
      for (const [nr, since] of [...state].filter(([, since]) => Date.now() - since > LEASE)) {
        const next = waiting.shift();
        if (!next) break;
        if (since > 0) again += 1;
        state.set(nr, Date.now());
        next.send({ kind, nr, maps });
      }
      await sleep(5);                                      // now the messages of the workers can arrive
    }
  }
  for (const child of workers) child.kill();
  return again;
}

/** A small random generator with a seed, because Math.random cannot start from a seed. */
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

async function main(): Promise<void> {
  const home = mkdtempSync(join(tmpdir(), "mr-"));
  const random = mulberry32(7), everything: Counts = {};
  const shares: Counts = { tea: 40, rice: 25, salt: 12, milk: 10, dal: 7, ghee: 4, egg: 2 };       // of 100 words
  const hundred = Object.entries(shares).flatMap(([word, share]) => Array<string>(share).fill(word));
  for (let nr = 0; nr < 8; nr++) {
    const words = Array.from({ length: 20_000 }, () => hundred[Math.floor(random() * 100)]);
    for (const word of words) everything[word] = (everything[word] ?? 0) + 1;
    writeFileSync(join(home, `in-${nr}`), words.join(" "));
  }
  //@ Which worker dies after how many finished tasks.
  const again = await coordinator(home, 8, { 1: 1, 2: 2 });                // worker 1 dies at its 2nd task, worker 2 at its 3rd
  const result: Counts = {};
  for (let r = 0; r < REDUCERS; r++) {
    const part: [string, number][] = JSON.parse(readFileSync(join(home, `out-${r}`), "utf8"));
    console.log(`out-${r}:`, part);
    Object.assign(result, Object.fromEntries(part));
  }
  console.log("tasks given out a second time:", again);
  const sum = Object.values(result).reduce((a, b) => a + b);
  console.log("words:", sum, " same as counting in one program:", isDeepStrictEqual(result, everything));
  rmSync(home, { recursive: true });
}

if (process.argv.length > 3) worker(process.argv[2], Number(process.argv[3]));
else await main();
