// 6.7 Resilience: when the neighbours are in trouble
// Program "bulkheads" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node bulkheads.ts (Node.js 22.18 or newer).

// One service, two neighbours on a real server. The reviews hang, the stock is healthy.
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);

const server = createServer(async (request, response) => {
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
const one = new Pool(10);
console.log("one pool of 10 workers:     buyers served quickly:", await minute(() => one), "of 20");
const shares: Record<string, Pool> = { "/reviews": new Pool(4), "/stock": new Pool(6) };
console.log("4 for reviews, 6 for stock: buyers served quickly:", await minute((path) => shares[path]), "of 20");
server.close();
server.closeAllConnections();
