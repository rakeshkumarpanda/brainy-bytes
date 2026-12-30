//@note The worker is this same file, started again with the word worker. The visitors of a crowd are async functions, so no lock is needed for the list of free processes.
// A tiny function platform: it starts a process when no free one is there, keeps it warm, and uses it again.
import { type ChildProcess, spawn } from "node:child_process";
import { once } from "node:events";
import { createInterface, type Interface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

/** One environment. This part runs in a process of its own. */
async function worker(): Promise<void> {
  //@ The work at the top of a function file. It runs once for each environment.
  await sleep(400);                                   // load libraries, open connections: the start that somebody must wait for
  console.log("ready");
  //@ After that the environment serves one request after another.
  for await (const _ of createInterface({ input: process.stdin })) {
    await sleep(100);
    console.log("done");
  }
}

type Environment = { child: ChildProcess; answers: Interface };

class Platform {
  private free: Environment[] = [];
  started = 0;

  async prepare(count: number): Promise<void> {
    //@ Environments that are made before anybody asks.
    for (let i = 0; i < count; i++) this.free.push(await this.start());
  }

  private async start(): Promise<Environment> {
    this.started++;
    const child = spawn(process.execPath, [fileURLToPath(import.meta.url), "worker"], { stdio: ["pipe", "pipe", "inherit"] });
    const answers = createInterface({ input: child.stdout! });
    await once(answers, "line");                      // wait until it says ready
    return { child, answers };
  }

  /** Answers one request and says whether it met a cold start. */
  async call(): Promise<boolean> {
    //@ Is there a free one that is warm.
    const warm = this.free.pop();                     // one request in one process at a time
    //@ If not, this request pays for the start.
    const environment = warm ?? await this.start();
    environment.child.stdin!.write("go\n");
    await once(environment.answers, "line");
    //@ The process is kept for the next request.
    this.free.push(environment);
    return warm === undefined;
  }

  async close(): Promise<void> {
    for (const { child } of this.free) {
      child.stdin!.end();
      await once(child, "exit");
    }
  }
}

async function crowd(platform: Platform, n: number): Promise<{ cold: number; slowest: number }> {
  const results = await Promise.all(Array.from({ length: n }, async () => {
    const start = performance.now();
    const cold = await platform.call();
    return { cold, took: performance.now() - start };
  }));
  return { cold: results.filter(r => r.cold).length, slowest: Math.max(...results.map(r => r.took)) };
}

if (process.argv[2] === "worker") {
  await worker();
} else {
  for (const prepared of [0, 4]) {
    const platform = new Platform();
    await platform.prepare(prepared);
    console.log(`${prepared} processes were started beforehand`);
    //@ The same five situations, without and with preparation.
    const crowds: [string, number][] = [["a first visitor", 1], ["the next one", 1], ["a crowd of 4", 4], ["the same crowd again", 4], ["a crowd of 6", 6]];
    for (const [name, n] of crowds) {
      const { cold, slowest } = await crowd(platform, n);
      console.log(`   ${name.padEnd(21)} cold starts: ${cold}, slowest answer ${slowest > 400 ? "above" : "below"} 0.4 s`);
    }
    console.log(`   processes started in all: ${platform.started}`);
    await platform.close();
  }
}
