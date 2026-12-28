// 6.8 Monolith to microservices and back
// Program "sunset" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node sunset.ts (Node.js 22.18 or newer).

// An old path of an API says goodbye in its headers, and a client that listens tells its owner.
import { once } from "node:events";
import http from "node:http";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const oldSince = new Date("2027-01-01T00:00:00Z");
const goneOn = new Date("2027-07-01T00:00:00Z");
const today = new Date("2027-06-01T00:00:00Z");          // we pretend, so that the output is always the same
const DAY = 24 * 60 * 60 * 1000;

const server = http.createServer((request, response) => {
  if (request.url?.startsWith("/v1/")) {
    response.setHeader("Deprecation", `@${oldSince.getTime() / 1000}`);
    response.setHeader("Sunset", goneOn.toUTCString());
    response.setHeader("Link", '</docs/move-to-v2>; rel="deprecation"');
  }
  response.end();
});

async function call(path: string): Promise<void> {
  const answer = await fetch(`http://127.0.0.1:${PORT}${path}`, { signal: AbortSignal.timeout(5000) });
  console.log(path, answer.status);
  for (const name of ["Deprecation", "Sunset", "Link"]) {
    const value = answer.headers.get(name);
    if (value) console.log(`   ${name}: ${value}`);
  }
  const sunset = answer.headers.get("Sunset");
  if (sunset) {
    const left = (Date.parse(sunset) - today.getTime()) / DAY;
    console.log(`   note to the owner: this path is gone in ${Math.floor(left)} days`);
  }
}

await once(server.listen(PORT, "127.0.0.1"), "listening");
await call("/v2/orders");
await call("/v1/orders");
server.close();
