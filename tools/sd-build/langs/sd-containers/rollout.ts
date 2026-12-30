//@note The program starts itself again as a second process for every copy. The customers are an async function that runs beside the rollout in one thread.
// A tiny Deployment and Service: three copies of a real web server are replaced while customers keep asking.
import { type ChildProcess, spawn } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const FIRST = Number(process.env.SD_HTTP_PORT ?? 8601);

/** The web server. This part runs in a process of its own. */
function serve(port: number, version: string, warmUp: number): void {
  const born = performance.now();
  createServer((_, response) => {
    //@ While it warms up, the server answers 503: not now.
    const warm = performance.now() - born > warmUp;          // it loads its data first
    response.writeHead(warm ? 200 : 503).end(version);
  }).listen(port, "127.0.0.1");
}

async function ask(port: number): Promise<{ status: number; text: string }> {
  try {
    const response = await fetch(`http://127.0.0.1:${port}/`, { signal: AbortSignal.timeout(1000) });
    return { status: response.status, text: await response.text() };
  } catch {
    return { status: 0, text: "" };
  }
}

class Pod {
  static count = 0;
  readonly port: number;
  private readonly process: ChildProcess;

  constructor(version: string) {
    this.port = FIRST + Pod.count++ % 8;
    this.process = spawn(process.execPath, [fileURLToPath(import.meta.url), String(this.port), version, "600"], { stdio: "inherit" });
  }

  async ready(): Promise<boolean> {
    //@ The readiness probe is an ordinary request, and 200 means ready.
    return (await ask(this.port)).status === 200;            // the readiness probe
  }

  async waitReady(): Promise<void> {
    while (!(await this.ready())) await sleep(50);
  }

  async stop(): Promise<void> {
    this.process.kill("SIGTERM");
    await once(this.process, "exit");
  }
}

async function rollout(careful: boolean): Promise<{ good: Record<string, number>; bad: number }> {
  const pods = [1, 2, 3].map(() => new Pod("v1"));
  for (const p of pods) await p.waitReady();
  //@ The list is the Service. Customers only ever ask copies on this list.
  const listed = [...pods];                                  // the Service: who may get requests
  const good: Record<string, number> = { v1: 0, v2: 0 };
  let bad = 0, going = true;

  async function customers(): Promise<void> {
    for (let n = 1; going; n++) {
      //@ The customers go round the list, one copy after another.
      const { status, text } = await ask(listed[n % listed.length].port);
      if (status === 200) good[text]++;
      else bad++;
      await sleep(10);
    }
  }

  const running = customers();
  for (const old of pods) {                                  // one after another
    //@ The new copy starts beside the old one, so for a moment there are four.
    const fresh = new Pod("v2");
    //@ The only difference between the two passes.
    if (careful) await fresh.waitReady();                    // only a warm copy is put on the list
    //@ The old copy leaves the list first and is stopped a moment later.
    listed[listed.indexOf(old)] = fresh;
    await sleep(200);                                        // let running requests finish
    await old.stop();
  }
  await sleep(300);
  going = false;
  await running;
  for (const p of listed) await p.stop();
  return { good, bad };
}

const [port, version, warmUp] = process.argv.slice(2);
if (port) {
  serve(Number(port), version, Number(warmUp));
} else {
  for (const careful of [false, true]) {
    const { good, bad } = await rollout(careful);
    console.log(careful ? "with a readiness probe:   " : "without a readiness probe:",
      "served by v1 and by v2:", good.v1 > 0 && good.v2 > 0, "  failed requests:", bad === 0 ? "none" : bad > 20 ? "dozens" : bad);
  }
}
