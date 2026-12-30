//@note The program starts itself again as a second process for every copy. The six customers are six async functions that run side by side in one thread, because each of them mostly waits.
// Three real copies of a program behind a small balancer. We replace them one by one while customers keep coming.
import { type ChildProcess, spawn } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const BASE = Number(process.env.SD_HTTP_PORT ?? 8601);

/** The app itself. This part runs in a process of its own. */
async function app(port: number, version: string): Promise<void> {
  //@ A real program needs time before it can work.
  await sleep(400);                                          // start up: load code, fill caches
  const server = createServer(async (request, response) => {
    if (request.url === "/") await sleep(30);
    const ok = !(request.url === "/ready" && version === "v3");         // v3 never becomes ready
    response.writeHead(ok ? 200 : 503).end(version);
  });
  //@ The door closes, but answers that have begun may finish. With the last one the process ends.
  process.on("SIGTERM", () => server.close());
  server.listen(port, "127.0.0.1");
}

function start(port: number, version: string): ChildProcess {
  return spawn(process.execPath, [fileURLToPath(import.meta.url), String(port), version], { stdio: "inherit" });
}

type Answer = { status: number; who: string };

async function ask(port: number, path = "/"): Promise<Answer> {
  try {
    const response = await fetch(`http://127.0.0.1:${port}${path}`, { signal: AbortSignal.timeout(2000) });
    return { status: response.status, who: await response.text() };
  } catch {
    return { status: 0, who: "nobody" };
  }
}

//@ We ask until the copy says yes, and we have limited patience.
async function ready(port: number, patience = 2000): Promise<boolean> {
  const end = performance.now() + patience;
  while (performance.now() < end) {
    if ((await ask(port, "/ready")).status === 200) return true;
    await sleep(50);
  }
  return false;
}

async function rollout(title: string, version: string, careful: boolean): Promise<void> {
  const copies = new Map([0, 1, 2].map(i => [BASE + i, start(BASE + i, "v1")]));
  const allReady = await Promise.all([...copies.keys()].map(port => ready(port)));
  if (!allReady.every(Boolean)) throw new Error("the first three copies did not start");
  let inUse = [...copies.keys()], turn = 0, stop = false;    // inUse is the list of the balancer
  const seen: Answer[] = [];

  async function customer(): Promise<void> {
    while (!stop) seen.push(await ask(inUse[turn++ % inUse.length]));
  }

  const people = Array.from({ length: 6 }, customer);
  await sleep(300);
  let result = "finished";
  for (const i of [0, 1, 2]) {
    const oldPort = BASE + i, newPort = BASE + 4 + i;
    if (!careful) {
      const old = copies.get(oldPort)!;
      //@ No goodbye. Requests that are being answered die with the process.
      old.kill("SIGKILL");                                   // pull the plug
      await once(old, "exit");
      copies.set(oldPort, start(oldPort, version));          // the balancer knows nothing of all this
      await sleep(800);
      continue;
    }
    copies.set(newPort, start(newPort, version));            // one more copy, so that nobody is missing
    if (!(await ready(newPort))) {
      result = "stopped, the new copy never became ready";
      break;
    }
    //@ First the new copy comes in, then the old one goes out. The number of hands never falls.
    inUse.push(newPort);
    inUse = inUse.filter(port => port !== oldPort);          // no new customers for the old copy
    //@ The longest answer takes 0.03 seconds, so 0.2 is plenty.
    await sleep(200);                                        // drain: answers that have begun may finish
    copies.get(oldPort)!.kill("SIGTERM");
    copies.delete(oldPort);
  }
  stop = true;
  await Promise.all(people);
  for (const copy of copies.values()) {
    copy.kill("SIGKILL");
    await once(copy, "exit");
  }
  const lost = seen.filter(a => a.status !== 200).length;
  const versions = [...new Set(seen.filter(a => a.status === 200).map(a => a.who))].sort();
  console.log(`${title}: ${result}`);
  console.log(`   answers from ${JSON.stringify(versions)}, failed: ${lost ? `${Math.round(100 * lost / seen.length)}%` : "none"}`);
}

const [port, version] = process.argv.slice(2);
if (port) {
  await app(Number(port), version);
} else {
  await rollout("pull the plug             ", "v2", false);
  await rollout("ready first, then drain   ", "v2", true);
  //@ The sick version.
  await rollout("a version that is not well", "v3", true);
}
