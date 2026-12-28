//@note In JavaScript a catch gets every error and cannot ask for a certain class of errors. So in the careful page only the question itself stands inside try, and a mistake in our own code after it would still be visible.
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
  //@ One second late. The page waits only 0.3 seconds.
  if (mood === "slow") await sleep(1000);
  if (mood === "error") {
    response.writeHead(500).end("something is broken");
    return;
  }
  const answer = await fetch(`http://127.0.0.1:${STOCK}${request.url}`, { signal: AbortSignal.timeout(5000) });
  const body = await answer.text();
  response.writeHead(200, { "Content-Length": body.length, Connection: "close" });
  //@ The answer promises eleven bytes, sends four, and hangs up.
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
    //@ One handler for everything, with a comment that has cost many companies money.
    return "sold out";                                      // it will hardly ever happen
  }
}

async function careful(): Promise<string> {
  let answer;
  try {
    answer = await ask();
  } catch {
    //@ Only the failures of the network. A mistake in our own code would still be visible.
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
