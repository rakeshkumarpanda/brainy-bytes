//@note fetch does not let us choose the header Host, so the requests are sent with node:http. A sorted array does the work of the heap, which is enough for four sites. Node.js has no reader for robots.txt, and ours knows only the rule Disallow for all robots.
// A small but complete crawler. The four sites are served by a real web server in this program, which keeps its own diary.
import { createHash } from "node:crypto";
import { once } from "node:events";
import http from "node:http";
import { text as readText } from "node:stream/consumers";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const diary: { site: string; path: string; time: number }[] = [];          // the visits as the web server sees them
const SITES: Record<string, Record<string, string>> = {
  "tea.example": { "/": "/green /black http://news.example/ /basket", "/green": "tea is green /", "/black": "tea is black /",
    "/print/green": "tea is green /", "/basket": "private" },
  "news.example": { "/": "/today http://tea.example/print/green http://cal.example/2026", "/today": "rain /" },
};
const ROBOTS: Record<string, string> = { "tea.example": "User-agent: *\nDisallow: /basket\n" };

function answer(site: string, path: string): [status: number, text: string] {
  //@ The broken site cannot even tell us its rules.
  if (path === "/robots.txt") return site === "down.example" ? [503, ""] : [200, ROBOTS[site] ?? ""];
  //@ A trap: each page has a link to the next day, for ever.
  if (site === "cal.example") return [200, `nothing on this day /${Number(path.slice(1)) + 1}`];
  const text = SITES[site]?.[path];
  return text === undefined ? [404, ""] : [200, text];
}

const server = http.createServer((request, response) => {
  const site = request.headers.host!, path = request.url!;
  diary.push({ site, path, time: performance.now() });
  const [status, text] = answer(site, path);
  response.writeHead(status).end(text);
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

async function visit(url: string): Promise<{ status: number; text: string }> {
  const { hostname, pathname } = new URL(url);
  const request = http.get({ host: "127.0.0.1", port: PORT, path: pathname, headers: { Host: hostname, "User-Agent": "TeaBot" }, timeout: 5000 });
  const [reply] = await once(request, "response") as [http.IncomingMessage];
  return { status: reply.statusCode ?? 0, text: await readText(reply) };
}

//@ A limit for each site, the only thing that helps against traps.
const GAP = 100, LIMIT = 8;                                     // milliseconds between two visits, pages for each site
const queues = new Map<string, string[]>();
const heap: { ready: number; site: string }[] = [];
const rest = new Map<string, number>();
const seen = new Set<string>(), prints = new Set<string>();
const rules = new Map<string, string[] | null>();               // the forbidden beginnings of paths, null means everything
const count: Record<string, number> = {};
const notes = { "page": 0, "same content": 0, "forbidden": 0, "site limit": 0, "error": 0 };

function add(url: string): void {
  if (seen.has(url)) return;
  seen.add(url);
  const site = new URL(url).hostname;
  if (!queues.has(site)) {
    queues.set(site, []);
    heap.push({ ready: rest.get(site) ?? 0, site });            // a site that rests keeps its rest
  }
  queues.get(site)!.push(url);
}

function allowed(site: string, url: string): boolean {
  const forbidden = rules.get(site);
  return !!forbidden && !forbidden.some((start) => new URL(url).pathname.startsWith(start));
}

add("http://tea.example/");
add("http://down.example/");
while (heap.length > 0) {
  //@ The heap gives the site that may be asked first.
  heap.sort((a, b) => a.ready - b.ready);
  const { ready, site } = heap.shift()!;
  while (performance.now() < ready) await sleep(ready - performance.now());
  if (!rules.has(site)) {                                       // the first visit reads the house rules
    const { status, text } = await visit(`http://${site}/robots.txt`);
    const forbidden = [...text.matchAll(/^Disallow: *(\S+)/gm)].map((match) => match[1]);
    //@ A server error means that everything is forbidden.
    rules.set(site, status >= 500 ? null : forbidden);
    rest.set(site, performance.now() + GAP);
    heap.push({ ready: rest.get(site)!, site });
    continue;
  }
  const queue = queues.get(site)!;
  let asked = false;
  while (queue.length > 0 && !asked) {
    const url = queue.shift()!;
    if (!allowed(site, url)) {
      notes["forbidden"]++;
    } else if ((count[site] ?? 0) >= LIMIT) {
      notes["site limit"]++;
    } else {
      asked = true;
      count[site] = (count[site] ?? 0) + 1;
      const { status, text } = await visit(url);
      //@ The check number of the content finds copies under other addresses.
      const mark = createHash("sha256").update(text).digest("hex");
      if (status !== 200) {
        notes["error"]++;
      } else if (prints.has(mark)) {
        notes["same content"]++;
      } else {
        prints.add(mark);
        notes["page"]++;
        for (const [link] of text.matchAll(/(?:http:\/)?\/\S*/g)) add(new URL(link, url).href);
      }
    }
  }
  if (asked) {
    //@ The pause begins again after each fetch.
    rest.set(site, performance.now() + GAP);
    heap.push({ ready: rest.get(site)!, site });
  } else {
    queues.delete(site);                                        // nothing is left, so the site leaves the heap
  }
}

console.log("result:", JSON.stringify(notes));
console.log("pages fetched for each site:", JSON.stringify(count));
const gaps = Object.values(Object.groupBy(diary, (line) => line.site))
  .flatMap((lines = []) => lines.slice(1).map((line, i) => line.time - lines[i].time));
console.log("the web server says: shortest pause for one site at least 0.1 s:", Math.min(...gaps) >= GAP);
console.log("the web server says: visits to /basket:", diary.filter((line) => line.path === "/basket").length,
  "  visits to down.example besides robots.txt:", diary.filter((line) => line.site === "down.example" && line.path !== "/robots.txt").length);
server.close();
