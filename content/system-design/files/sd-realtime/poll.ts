// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "poll" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node poll.ts (Node.js 22.18 or newer).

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
    await once(arrived, "news", { signal: AbortSignal.timeout(wait * 1000) }).catch(() => "the time is over");
  }
  response.end(JSON.stringify(news.slice(after)));
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

async function writer(): Promise<void> {                              // something happens after 0.7, 1.3 and 2.8 seconds
  for (const [pause, text] of [[700, "goal"], [600, "goal"], [1500, "end"]] as const) {
    await sleep(pause);
    news.push({ text, at: performance.now() });
    arrived.emit("news");                                             // wake every open question
  }
}

async function reader(pause: number, wait: number): Promise<[number, string[]]> {
  news.length = 0;
  requests = 0;
  const delays: string[] = [];
  const writing = writer();
  while (delays.length < 3) {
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
