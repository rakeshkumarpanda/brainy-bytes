// 6.9 Testing distributed systems
// Program "faults" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node faults.ts (Node.js 22.18 or newer).

// A small saboteur between a shop and its stock service. It can delay, answer with an error, or cut in the middle.
import { once } from "node:events";
import http from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const BASE = Number(process.env.SD_HTTP_PORT ?? "8601");
const [STOCK, BETWEEN] = [BASE, BASE + 1];
let mood = "calm";                                          // what the saboteur does right now

const stock = http.createServer((request, response) => {
  response.end('{"left": 3}');
});

const saboteur = http.createServer(async (request, response) => {
  if (mood === "slow") await sleep(1000);
  if (mood === "error") {
    response.writeHead(500).end("something is broken");
    return;
  }
  const answer = await fetch(`http://127.0.0.1:${STOCK}${request.url}`, { signal: AbortSignal.timeout(5000) });
  const body = await answer.text();
  response.writeHead(200, { "Content-Length": body.length, Connection: "close" });
  response.end(mood === "cut" ? body.slice(0, 4) : body);
});

async function ask(): Promise<{ status: number; body: string }> {
  const answer = await fetch(`http://127.0.0.1:${BETWEEN}/stock/7`, { signal: AbortSignal.timeout(300) });
  return { status: answer.status, body: await answer.text() };
}

async function careless(): Promise<string> {
  try {
    const { body } = await ask();
    return `only ${JSON.parse(body).left} left`;
  } catch {
    return "sold out";                                      // it will hardly ever happen
  }
}

async function careful(): Promise<string> {
  let answer;
  try {
    answer = await ask();
  } catch {
    return "available, ask us";
  }
  if (answer.status !== 200) return "available, ask us";
  return `only ${JSON.parse(answer.body).left} left`;
}

await once(stock.listen(STOCK, "127.0.0.1"), "listening");
await once(saboteur.listen(BETWEEN, "127.0.0.1"), "listening");

console.log("mood     careless page       careful page");
for (mood of ["calm", "slow", "error", "cut", "calm"]) {
  console.log(mood.padEnd(8), (await careless()).padEnd(19), await careful());
}
process.exit();                                             // the slow answers may still be on their way
