// 7.6 Containers and Kubernetes from zero
// Program "rollout" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node rollout.ts (Node.js 22.18 or newer).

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
  const listed = [...pods];                                  // the Service: who may get requests
  const good: Record<string, number> = { v1: 0, v2: 0 };
  let bad = 0, going = true;

  async function customers(): Promise<void> {
    for (let n = 1; going; n++) {
      const { status, text } = await ask(listed[n % listed.length].port);
      if (status === 200) good[text]++;
      else bad++;
      await sleep(10);
    }
  }

  const running = customers();
  for (const old of pods) {                                  // one after another
    const fresh = new Pod("v2");
    if (careful) await fresh.waitReady();                    // only a warm copy is put on the list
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
