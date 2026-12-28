//@note Both servers come from the module node:http, and the edge asks the origin with fetch. Everything runs in one thread, so the counter and the store need no lock. The times are in milliseconds.
// A small edge server with a cache, in front of an origin. It obeys the Cache-Control header of the origin.
import { once } from "node:events";
import http from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const EDGE = Number(process.env.SD_HTTP_PORT ?? "8601"), ORIGIN = EDGE + 100;
let menu = { text: "soup 90, tea 20", version: 1 };
let asked = 0;                                              // requests that reached the origin

const origin = http.createServer((request, response) => {
  asked += 1;
  if (request.url === "/account") {
    //@ A page for one person. The edge must not keep it.
    response.writeHead(200, { "Cache-Control": "private, no-store" }).end("Asha, 3 orders");
    return;
  }
  const tag = `"v${menu.version}"`;
  //@ The label of the menu: one second fresh, and usable for 60 seconds if the origin is down.
  const headers = { ETag: tag, "Cache-Control": "max-age=1, stale-if-error=60" };
  if (request.headers["if-none-match"] === tag) {           // the edge already has this version
    //@ Not modified: only the header travels, no content.
    response.writeHead(304, headers).end();
    return;
  }
  response.writeHead(200, headers).end(menu.text);
});

type Copy = { body: string; tag: string; maxAge: number; time: number };
const store = new Map<string, Copy>();

const edge = http.createServer(async (request, response) => {
  const path = request.url ?? "/";
  const reply = (status: number, body: string, cache: string) => response.writeHead(status, { "X-Cache": cache }).end(body);
  const copy = store.get(path);
  //@ Fresh copy: the origin hears nothing.
  if (copy && Date.now() - copy.time < copy.maxAge) return reply(200, copy.body, "HIT");
  let answer: Response, body: string;
  try {
    //@ A stale copy is not thrown away. The edge asks whether its version is still the newest.
    const headers: Record<string, string> = copy ? { "If-None-Match": copy.tag } : {};
    answer = await fetch(`http://127.0.0.1:${ORIGIN}${path}`, { headers });
    body = await answer.text();
  } catch {                                                 // the origin is down
    //@ The origin is dead, and an old menu is better than none.
    if (copy) return reply(200, copy.body, "STALE");
    return reply(502, "no answer from the origin", "ERROR");
  }
  if (copy && answer.status === 304) {                      // not modified: the copy is good again
    copy.time = Date.now();
    return reply(200, copy.body, "REVALIDATED");
  }
  const rules = answer.headers.get("Cache-Control") ?? "";
  const age = rules.match(/max-age=(\d+)/);
  //@ Store it only if the label allows it.
  if (age && !rules.includes("private") && !rules.includes("no-store")) {
    store.set(path, { body, tag: answer.headers.get("ETag") ?? "", maxAge: Number(age[1]) * 1000, time: Date.now() });
  }
  reply(200, body, "MISS");
});

async function get(path: string): Promise<void> {
  const before = asked;
  const answer = await fetch(`http://127.0.0.1:${EDGE}${path}`);
  const text = await answer.text();
  const cache = (answer.headers.get("X-Cache") ?? "").padEnd(12);
  console.log(`  GET ${path.padEnd(9)} ${answer.status} ${cache} origin asked: ${asked > before ? "yes" : "no "}  ${text}`);
}

await once(origin.listen(ORIGIN, "127.0.0.1"), "listening");
await once(edge.listen(EDGE, "127.0.0.1"), "listening");
console.log("the first two visitors");
await get("/menu");
await get("/menu");
await sleep(1100);
console.log("after the copy is too old");
await get("/menu");
await get("/menu");
menu = { text: "soup 95, tea 20", version: 2 };
console.log("the menu has changed at the origin");
await get("/menu");
await sleep(1100);
console.log("a second later");
await get("/menu");
console.log("a private page, twice");
await get("/account");
await get("/account");
origin.close();
origin.closeAllConnections();
await sleep(1100);
console.log("the origin is down");
await get("/menu");
await get("/account");
edge.close();
edge.closeAllConnections();
