//@note Node has one thread, so its workers are not threads. The class Pool lets only so many requests run at the same time, and the others wait in a line. The effect on the customers is the same. The package p-limit does this work in a real project.
// One service, two neighbours on a real server. The reviews hang, the stock is healthy.
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);

const server = createServer(async (request, response) => {
  //@ The reviews hang. The stock is as quick as ever.
  await sleep(request.url === "/reviews" ? 2000 : 20);
  response.end("ok");
});

class Pool {
  #free: number;
  #line: (() => void)[] = [];

  constructor(workers: number) {
    this.#free = workers;
  }

  async submit(job: () => Promise<void>): Promise<void> {
    if (this.#free > 0) this.#free--;
    else await new Promise<void>((resolve) => this.#line.push(resolve));
    try {
      await job();
    } finally {
      const next = this.#line.shift();                      // the worker takes the next one in the line
      if (next) next();
      else this.#free++;
    }
  }
}

async function fetchText(path: string): Promise<string> {
  const response = await fetch(`http://127.0.0.1:${PORT}${path}`);
  return response.text();
}

/** 20 customers want reviews and 20 want to buy. Who has waited less than half a second? */
async function minute(poolFor: (path: string) => Pool): Promise<number> {
  let quick = 0;
  const jobs: Promise<void>[] = [];
  for (let i = 0; i < 20; i++) {
    for (const path of ["/reviews", "/stock"]) {
      //@ The clock starts when the customer comes and not when a worker has time for him.
      const came = performance.now();
      jobs.push(poolFor(path).submit(async () => {
        await fetchText(path);
        if (path === "/stock" && performance.now() - came < 500) quick++;
      }));
    }
  }
  await Promise.all(jobs);
  return quick;
}

await once(server.listen(PORT, "127.0.0.1", 100), "listening");
//@ Everybody shares the same ten workers.
const one = new Pool(10);
console.log("one pool of 10 workers:     buyers served quickly:", await minute(() => one), "of 20");
//@ The same ten workers, divided.
const shares: Record<string, Pool> = { "/reviews": new Pool(4), "/stock": new Pool(6) };
console.log("4 for reviews, 6 for stock: buyers served quickly:", await minute((path) => shares[path]), "of 20");
server.close();
server.closeAllConnections();
