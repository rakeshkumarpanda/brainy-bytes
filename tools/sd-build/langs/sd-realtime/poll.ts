//@note A waiting request is only a promise here, so thousands of them can wait in one process. Node.js changes to other work only at an await. Nothing can come between looking at the list and starting to wait, and that is why no lock is needed.
// Three pieces of news in three seconds. A client that asks every half second against one whose question stays open.
import { EventEmitter, once } from "node:events";
import http from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

type News = { text: string; at: number };

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const news: News[] = [];
const arrived = new EventEmitter();
let requests = 0;

const server = http.createServer(async (request, response) => {       // /news?after=2&wait=10
  const query = new URL(request.url ?? "", "http://localhost").searchParams;
  const after = Number(query.get("after")), wait = Number(query.get("wait"));
  requests += 1;
  if (news.length <= after && wait > 0) {                             // wait=0 answers at once
    //@ The heart of long polling. The request sleeps here until there is something newer or the time is over. With wait=0 it does not sleep at all.
    await once(arrived, "news", { signal: AbortSignal.timeout(wait * 1000) }).catch(() => "the time is over");
  }
  response.end(JSON.stringify(news.slice(after)));
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

async function writer(): Promise<void> {                              // something happens after 0.7, 1.3 and 2.8 seconds
  for (const [pause, text] of [[700, "goal"], [600, "goal"], [1500, "end"]] as const) {
    await sleep(pause);
    news.push({ text, at: performance.now() });
    //@ Whoever adds news wakes all waiting requests.
    arrived.emit("news");                                             // wake every open question
  }
}

async function reader(pause: number, wait: number): Promise<[number, string[]]> {
  news.length = 0;
  requests = 0;
  const delays: string[] = [];
  const writing = writer();
  while (delays.length < 3) {
    //@ The client says what it knows already, so nothing is lost between two requests.
    const answer = await fetch(`http://127.0.0.1:${PORT}/news?after=${delays.length}&wait=${wait}`);
    const fresh = (await answer.json()) as News[];
    delays.push(...fresh.map(({ at }) => ((performance.now() - at) / 1000).toFixed(1)));
    await sleep(pause);
  }
  await writing;
  return [requests, delays];
}

for (const [name, pause, wait] of [["ask every 0.5 s", 500, 0], ["ask every 0.1 s", 100, 0], ["long polling", 0, 10]] as const) {
  const [count, delays] = await reader(pause, wait);
  console.log(`${name.padEnd(16)} about ${String(count).padStart(2)} requests, the news arrived [${delays.join(", ")}] s late`);
}
server.closeAllConnections();
server.close();
