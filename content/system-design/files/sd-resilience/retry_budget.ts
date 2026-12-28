// 6.7 Resilience: when the neighbours are in trouble
// Program "retry_budget" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node retry_budget.ts (Node.js 22.18 or newer).

// A client with a retry budget against a real server that counts what it receives.
import { once } from "node:events";
import { createServer } from "node:http";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
let received = 0;
let broken = (n: number) => false;                          // decides whether request number n fails

const server = createServer((request, response) => {
  received++;
  response.statusCode = broken(received) ? 503 : 200;
  response.end();
});

class Client {
  #tries: number;
  #most: number | undefined;
  #ratio: number;
  #tokens: number;

  constructor({ tries = 4, most, ratio = 0.1 }: { tries?: number; most?: number; ratio?: number } = {}) {
    this.#tries = tries;
    this.#most = most;
    this.#ratio = ratio;
    this.#tokens = most ?? 0;
  }

  async #once(): Promise<boolean> {
    const response = await fetch(`http://127.0.0.1:${PORT}/`);
    await response.text();
    return response.ok;
  }

  async get(): Promise<boolean> {
    for (let attempt = 0; attempt < this.#tries; attempt++) {
      const ok = await this.#once();
      if (this.#most === undefined) {
        if (ok) return true;
        continue;
      }
      if (ok) {
        this.#tokens = Math.min(this.#most, this.#tokens + this.#ratio);
        return true;
      }
      this.#tokens = Math.max(0, this.#tokens - 1);
      if (this.#tokens <= this.#most / 2) return false;
    }
    return false;
  }
}

await once(server.listen(PORT, "127.0.0.1"), "listening");
const days: [name: string, rule: (n: number) => boolean][] = [
  ["one failure in 20", (n) => n % 20 === 0],
  ["everything fails", () => true],
];
for (const [day, rule] of days) {
  broken = rule;
  console.log(day);
  const clients = {
    "no retries at all": new Client({ tries: 1 }),
    "up to 4 tries": new Client(),
    "4 tries with a budget": new Client({ most: 10 }),
  };
  for (const [name, client] of Object.entries(clients)) {
    received = 0;
    let good = 0;
    for (let click = 0; click < 200; click++) if (await client.get()) good++;
    console.log(`  ${name.padEnd(22)} 200 clicks, ${String(good).padStart(3)} succeeded, the server received ${received}`);
  }
}
server.close();
server.closeAllConnections();
