// 2.1 Load balancers, proxies and gateways
// Program "modring" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node modring.ts (Node.js 22.18 or newer).

// 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
import { createHash } from "node:crypto";

const h = (text: string) => createHash("sha256").update(text).digest().readUInt32BE(0);

const range = (n: number) => Array.from({ length: n }, (_, i) => i);
const users = range(1000).map(i => h(`user-${i}`));

function byModulo(n: number): number[] {
  return users.map(u => u % n);
}

function byRing(n: number, points: number): number[] {
  const ring = range(n).flatMap(s => range(points).map(p => ({ at: h(`server-${s}-${p}`), server: s })));
  ring.sort((a, b) => a.at - b.at);
  return users.map(u => {
    let low = 0, high = ring.length;         // the next point clockwise lies between low and high
    while (low < high) {
      const middle = (low + high) >> 1;
      if (ring[middle].at <= u) low = middle + 1;
      else high = middle;
    }
    return ring[low % ring.length].server;
  });
}

function report(name: string, before: number[], after: number[]): void {
  const moved = before.filter((server, i) => server !== after[i]).length;
  const sizes = range(5).map(s => after.filter(server => server === s).length);
  const percent = (moved / users.length * 100).toFixed(0).padStart(3);
  console.log(`${name.padEnd(22)} moved ${percent}%   users per server [${sizes.join(", ")}]`);
}

report("hash modulo N", byModulo(4), byModulo(5));
report("ring, 1 point each", byRing(4, 1), byRing(5, 1));
report("ring, 100 points each", byRing(4, 100), byRing(5, 100));
