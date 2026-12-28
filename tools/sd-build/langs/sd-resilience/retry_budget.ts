//@note The function fetch never repeats a request because of its status code. Libraries such as got do, so look at their settings before you add retries of your own.
// A client with a retry budget against a real server that counts what it receives.
import { once } from "node:events";
import { createServer } from "node:http";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
let received = 0;
let broken = (n: number) => false;                          // decides whether request number n fails

const server = createServer((request, response) => {
  //@ The server counts every request, wanted or not.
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
      //@ The client without a budget goes on, whatever happens.
      if (this.#most === undefined) {
        if (ok) return true;
        continue;
      }
      if (ok) {
        //@ A success earns a tenth of a token.
        this.#tokens = Math.min(this.#most, this.#tokens + this.#ratio);
        return true;
      }
      //@ A failure costs a whole one.
      this.#tokens = Math.max(0, this.#tokens - 1);
      //@ Half empty: report the failure and do not repeat.
      if (this.#tokens <= this.#most / 2) return false;
    }
    return false;
  }
}

await once(server.listen(PORT, "127.0.0.1"), "listening");
const days: [name: string, rule: (n: number) => boolean][] = [
  //@ A normal day with small accidents, and a day on which nothing works.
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
