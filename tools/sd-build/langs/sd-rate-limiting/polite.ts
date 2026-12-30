//@note The server needs no lock. Node.js runs one piece of code at a time, and there is no await between reading the bucket and writing it back. The function fetch gives a refusal back as a normal answer and not as an error.
// A server with a limit and two clients that each need 10 answers. One reads the waiting time, one does not.
import { once } from "node:events";
import http from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8000");
//@ Four at once, then two per second for each key.
const SIZE = 4, RATE = 2;
const buckets = new Map<string, { tokens: number; last: number }>();

const seconds = (): number => performance.now() / 1000;

const server = http.createServer((request, response) => {
  const who = String(request.headers["x-api-key"]), now = seconds();
  //@ One process, so its own memory is enough here. No other request can come in between.
  const bucket = buckets.get(who) ?? { tokens: SIZE, last: now };
  const tokens = Math.min(SIZE, bucket.tokens + (now - bucket.last) * RATE);
  const ok = tokens >= 1;
  buckets.set(who, { tokens: ok ? tokens - 1 : tokens, last: now });
  //@ The status tells the program what happened.
  response.statusCode = ok ? 200 : 429;
  //@ Retry-After has whole seconds, so round up, or the client is early.
  if (!ok) response.setHeader("Retry-After", Math.floor((1 - tokens) / RATE) + 1);
  response.end(ok ? "here you are" : "too many requests");
});

async function ask(who: string): Promise<{ status: number; wait: number }> {
  const answer = await fetch(`http://127.0.0.1:${PORT}/`, { headers: { "X-Api-Key": who } });
  await answer.text();
  return { status: answer.status, wait: Number(answer.headers.get("Retry-After")) };
}

async function client(who: string, patient: boolean): Promise<void> {
  let good = 0, refused = 0;
  const start = seconds();
  while (good < 10) {
    const { status, wait } = await ask(who);
    if (status === 200) {
      good += 1;
    } else {
      refused += 1;
      //@ The only difference between the two clients.
      await sleep(patient ? wait * 1000 : 10);
    }
  }
  const shown = patient ? refused : `more than ${Math.floor(refused / 100) * 100}`;
  console.log(`${who.padEnd(8)} ${good} answers, refused ${shown} times, finished after about ${Math.round(seconds() - start)} s`);
}

await once(server.listen(PORT, "127.0.0.1"), "listening");
await client("patient", true);
await client("hasty", false);
server.close();
server.closeAllConnections();
