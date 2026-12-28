//@note Node runs one thread, so nothing has to be put aside. The function that leaves waits with await, and meanwhile the server goes on. The program starts itself as a second process, and a line of output tells that the copy is ready.
//@varies In the row finish the answer after cut off changes from run to run. It is some when a request stands in the waiting line of the operating system in the very moment in which the door closes.
// A real server process gets a real SIGTERM while requests arrive. A second copy takes over.
// The client plays the load balancer, and hears of the stop only half a second later.
import { type ChildProcess, spawn } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);

function serve(port: number, how: string): void {
  const server = createServer(async (request, response) => {
    await sleep(200);                                         // every request takes 0.2 s
    response.end("ok");
  });
  //@ Leaving waits with await, so the server can go on meanwhile.
  process.on("SIGTERM", async () => {
    //@ The careless way: the process ends in the middle of its sentences.
    if (how === "at once") process.exit(1);                   // gone, in the middle of everything
    //@ Keep serving until the news has reached everyone.
    if (how === "wait and finish") await sleep(800);          // the news needs time to spread
    //@ The door closes. Requests that are inside go on, and when the last one is done, the program ends.
    server.close();
  });
  server.listen(port, "127.0.0.1", () => console.log("ready"));
}

async function start(port: number, how: string): Promise<ChildProcess> {
  const copy = spawn(process.execPath, [fileURLToPath(import.meta.url), String(port), how], { stdio: ["ignore", "pipe", "inherit"] });
  await once(copy.stdout, "data");                            // wait until it is ready
  return copy;
}

type Result = "served" | "refused" | "cut off";

async function ask(port: number): Promise<Result> {
  try {
    const response = await fetch(`http://127.0.0.1:${port}/`, { headers: { connection: "close" }, signal: AbortSignal.timeout(5000) });
    await response.text();
    return "served";
  } catch (error) {
    const cause = (error as Error).cause as { code?: string } | undefined;
    return cause?.code === "ECONNREFUSED" ? "refused" : "cut off";
  }
}

async function story(how: string): Promise<void> {
  const [old, fresh] = await Promise.all([start(PORT, how), start(PORT + 3, how)]);
  const ended = once(old, "exit");
  const people: Promise<Result>[] = [];
  const begin = performance.now();
  let told = false;
  for (let now = 0; now < 1500; now = performance.now() - begin) {
    if (now > 400 && !told) {
      old.kill("SIGTERM");
      told = true;
    }
    //@ The balancer sends to the old copy until 0.9 seconds, although the signal came at 0.4.
    people.push(ask(now < 900 ? PORT : PORT + 3));            // the balancer knows it 0.5 s after the signal
    await sleep(50);
  }
  const results = await Promise.all(people);
  await ended;
  fresh.kill("SIGKILL");
  await once(fresh, "exit");
  const some = (what: Result) => (results.includes(what) ? "some" : "none");
  const all = results.every((result) => result === "served");
  console.log(`${how.padEnd(16)} refused: ${some("refused")}, cut off: ${some("cut off")}, all requests served: ${all}`);
}

const [port, how] = process.argv.slice(2);
if (port) serve(Number(port), how);
else for (const how of ["at once", "finish", "wait and finish"]) await story(how);
