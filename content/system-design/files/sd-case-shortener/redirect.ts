// 8.1 URL shortener and pastebin
// Program "redirect" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node redirect.ts (Node.js 22.18 or newer).

// A real little server that answers with 301 or 302, and a browser that remembers what it is allowed to remember.
import { once } from "node:events";
import http from "node:http";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
let target = "/old";
let seen = 0;                                      // the clicks that reached the server
type Rule = [status: number, cache: string | null];
const ANSWERS: Record<string, Rule> = { "/a": [301, null], "/b": [302, null], "/c": [302, "private, max-age=90"] };

const server = http.createServer((request, response) => {
  const [status, cache] = ANSWERS[request.url!];
  seen += 1;
  response.setHeader("Location", target);
  if (cache) response.setHeader("Cache-Control", cache);
  response.writeHead(status).end();
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

class Browser {
  memory = new Map<string, { place: string; until: number }>();

  async click(path: string, second: number): Promise<[string, string]> {
    const known = this.memory.get(path);
    if (known && second < known.until) return [known.place, "from memory"];
    const answer = await fetch(`http://127.0.0.1:${PORT}${path}`, { redirect: "manual" });
    const place = answer.headers.get("location") ?? "";
    const maxAge = answer.headers.get("cache-control")?.match(/max-age=(\d+)/);
    if (maxAge) this.memory.set(path, { place, until: second + Number(maxAge[1]) });
    else if (answer.status === 301) this.memory.set(path, { place, until: Infinity });     // 301 may be kept without being asked to, 302 may not
    return [place, `asked, ${answer.status}`];
  }
}

for (const [path, rule] of Object.entries(ANSWERS)) {
  const browser = new Browser();
  let wrong = 0;
  target = "/old";
  seen = 0;
  console.log(path, rule);
  for (let n = 0; n < 6; n++) {                    // one click each minute, the link is changed after the third
    if (n === 3) target = "/new";
    const [place, how] = await browser.click(path, n * 60);
    const bad = place !== target;
    if (bad) wrong += 1;
    console.log(`   ${String(n * 60).padStart(3)} s  ${how.padEnd(12)} goes to ${place}${bad ? "   WRONG PAGE" : ""}`);
  }
  console.log(`   the server counted ${seen} of 6 clicks, ${wrong} went to the wrong page`);
}
server.close();
