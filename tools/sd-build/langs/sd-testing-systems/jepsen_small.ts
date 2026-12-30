//@note The program starts itself again as the store. The random numbers come from mulberry32, a small generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers are others than those of Python, so the saboteur strikes at other places and the counts differ. The verdict is the same, the early store loses confirmed numbers and the late one loses none.
// The method of Jepsen in small: a real process, a saboteur with kill -9, a history, and an examiner.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { appendFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";

type Mode = "early" | "late";
type History = [n: number, answer: string][];

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

async function store(path: string, mode: Mode): Promise<void> {
  let waiting: string[] = [];
  const write = () => {
    appendFileSync(path, waiting.join(""));
    waiting = [];
  };
  for await (const line of createInterface({ input: process.stdin })) {
    const [word, n] = line.split(" ");
    if (word === "read") {
      write();
      console.log(readFileSync(path, "utf8").trim().split("\n").join(","));
      continue;
    }
    waiting.push(n + "\n");
    //@ Late: write each number before the ok. Early: collect five first.
    if (mode === "late" || waiting.length === 5) write();      // late: write first, confirm afterwards
    console.log("ok");
  }
}

function start(path: string, mode: Mode) {
  const child = spawn(process.execPath, [import.meta.filename, path, mode], { stdio: ["pipe", "pipe", "inherit"] });
  return { child, answers: createInterface({ input: child.stdout })[Symbol.asyncIterator]() };
}

type Store = ReturnType<typeof start>;

async function say(p: Store, text: string): Promise<string> {
  p.child.stdin.write(text + "\n");
  const { value } = await p.answers.next();
  return value ?? "";
}

async function test(mode: Mode, seed: number): Promise<{ history: History; final: Set<number> }> {
  const random = mulberry32(seed);
  const path = join(mkdtempSync(join(tmpdir(), "store-")), "store.txt");
  let p = start(path, mode);
  const history: History = [];
  for (let n = 1; n <= 100; n++) {
    //@ In five of a hundred cases the saboteur strikes in the middle of a request.
    if (random() < 0.05) {                                     // the saboteur
      p.child.stdin.write(`add ${n}\n`);
      p.child.kill("SIGKILL");                                 // no goodbye, the process is gone
      await once(p.child, "exit");
      //@ The honest third answer.
      history.push([n, "unknown"]);                            // we do not know, and we say so
      p = start(path, mode);
    } else {
      history.push([n, await say(p, `add ${n}`)]);
    }
  }
  const final = new Set((await say(p, "read")).split(",").map(Number));
  p.child.stdin.end();
  await once(p.child, "exit");
  return { history, final };
}

function examine({ history, final }: { history: History; final: Set<number> }) {
  const those = (wanted: string) => new Set(history.filter(([, answer]) => answer === wanted).map(([n]) => n));
  const ok = those("ok"), unknown = those("unknown");
  return {
    confirmed: ok.size,
    unknown: unknown.size,
    //@ Confirmed and not there. This is the broken promise.
    lost: [...ok].filter((n) => !final.has(n)),
    //@ There, although nobody ever sent it.
    invented: [...final].filter((n) => !ok.has(n) && !unknown.has(n)),
  };
}

const [path, mode] = process.argv.slice(2);
if (path) {
  await store(path, mode as Mode);
} else {
  for (const mode of ["early", "late"] as const) {
    console.log(mode, JSON.stringify(examine(await test(mode, 7))));
  }
}
