//@note The two programs inside are this same file, started again with the word hungry or busy.
//@varies Memory of Node itself counts against the limit as well, so the last size may be 80 or 90 MB.
// Two promises that the Linux kernel keeps for every container: how much memory, and how much processor time.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdirSync, readFileSync, rmdirSync, writeFileSync } from "node:fs";
import { text } from "node:stream/consumers";
import { fileURLToPath } from "node:url";

const ROOT = "/sys/fs/cgroup";
//@ Newer systems have cgroup version 2 with other file names. The recording was made with version 1.
const V2 = existsSync(ROOT + "/cgroup.controllers");         // newer systems have version 2, older ones version 1

function group(kind: string, name: string): string {
  const path = V2 ? `${ROOT}/${name}` : `${ROOT}/${kind}/${name}`;
  //@ Version 2 must first be told which kinds of limits the groups below may use.
  if (V2) writeFileSync(ROOT + "/cgroup.subtree_control", `+${kind}`);
  mkdirSync(path, { recursive: true });
  return path;
}

async function runIn(path: string, program: string): Promise<[ending: string, lines: string[]]> {
  //@ The child waits for a line of input, so that it is in the group before it starts to work.
  const child = spawn(process.execPath, [fileURLToPath(import.meta.url), program], { stdio: ["pipe", "pipe", "inherit"] });
  writeFileSync(path + "/cgroup.procs", String(child.pid));
  child.stdin.end("go\n");
  const [out, [code, signal]] = await Promise.all([text(child.stdout), once(child, "exit")]);
  return [signal ?? String(code), out.trim().split("\n")];
}

function hungry(): void {
  const held: Buffer[] = [];
  for (let i = 1; i <= 20; i++) {
    //@ The bytes are really written, so that they really occupy memory.
    held.push(Buffer.alloc(10_000_000, "x"));                // ten million bytes, really written
    console.log(held.length * 10);
  }
}

function busy(): void {
  const end = performance.now() + 3000;
  while (performance.now() < end);
  //@ cpuUsage counts only the time in which the program really had a processor.
  const { user, system } = process.cpuUsage();               // in millionths of a second
  console.log(((user + system) / 1e6).toFixed(1));
}

async function main(): Promise<void> {
  const mem = group("memory", "sd-memory");
  //@ The limit is one number in one file.
  writeFileSync(mem + (V2 ? "/memory.max" : "/memory.limit_in_bytes"), "100000000");
  const [ending, sizes] = await runIn(mem, "hungry");
  console.log("memory limit 100 MB, the program wants 200 MB");
  console.log("   last size it reported:", sizes.at(-1), "MB");
  console.log("   it ended with signal:", ending);

  const cpu = group("cpu", "sd-cpu");
  //@ The kernel counts how many periods ended with a forced pause.
  const pauses = (): number => Number(/nr_throttled (\d+)/.exec(readFileSync(cpu + "/cpu.stat", "utf8"))![1]);
  //@ So many thousandths of a second of work in each tenth of a second.
  for (const share of [100, 50, 20]) {                       // thousandths of a second in each tenth of a second
    if (V2) writeFileSync(cpu + "/cpu.max", `${share * 1000} 100000`);
    else writeFileSync(cpu + "/cpu.cfs_quota_us", String(share * 1000));
    const before = pauses();
    const [, [work]] = await runIn(cpu, "busy");
    const often = pauses() - before > 5;
    console.log(`limit ${String(share).padStart(3)} ms of every 100 ms: 3 seconds on the clock, `
      + `about ${work} s of work, stopped ${often ? "often" : "hardly ever"}`);
  }
  rmdirSync(mem);
  rmdirSync(cpu);
}

const [program] = process.argv.slice(2);
if (program) {
  readFileSync(0);                                           // wait for the start signal
  if (program === "hungry") hungry();
  else busy();
} else {
  await main();
}
