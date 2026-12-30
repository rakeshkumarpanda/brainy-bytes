// 6.9 Testing distributed systems
// Program "jepsen_small" in JavaScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node jepsen_small.js (Node.js 22 or newer).

// The method of Jepsen in small: a real process, a saboteur with kill -9, a history, and an examiner.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { appendFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";

function mulberry32(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

async function store(path, mode) {
  let waiting = [];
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
    if (mode === "late" || waiting.length === 5) write();      // late: write first, confirm afterwards
    console.log("ok");
  }
}

function start(path, mode) {
  const child = spawn(process.execPath, [import.meta.filename, path, mode], { stdio: ["pipe", "pipe", "inherit"] });
  return { child, answers: createInterface({ input: child.stdout })[Symbol.asyncIterator]() };
}

async function say(p, text) {
  p.child.stdin.write(text + "\n");
  const { value } = await p.answers.next();
  return value ?? "";
}

async function test(mode, seed) {
  const random = mulberry32(seed);
  const path = join(mkdtempSync(join(tmpdir(), "store-")), "store.txt");
  let p = start(path, mode);
  const history = [];
  for (let n = 1; n <= 100; n++) {
    if (random() < 0.05) {                                     // the saboteur
      p.child.stdin.write(`add ${n}\n`);
      p.child.kill("SIGKILL");                                 // no goodbye, the process is gone
      await once(p.child, "exit");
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

function examine({ history, final }) {
  const those = (wanted) => new Set(history.filter(([, answer]) => answer === wanted).map(([n]) => n));
  const ok = those("ok"), unknown = those("unknown");
  return {
    confirmed: ok.size,
    unknown: unknown.size,
    lost: [...ok].filter((n) => !final.has(n)),
    invented: [...final].filter((n) => !ok.has(n) && !unknown.has(n)),
  };
}

const [path, mode] = process.argv.slice(2);
if (path) {
  await store(path, mode);
} else {
  for (const mode of ["early", "late"]) {
    console.log(mode, JSON.stringify(examine(await test(mode, 7))));
  }
}
