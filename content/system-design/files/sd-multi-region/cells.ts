// 7.5 Several regions and disaster recovery
// Program "cells" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node cells.ts (Node.js 22.18 or newer).

// A bad release and a poisonous customer, with one big system and with ten cells.
import { createHash } from "node:crypto";

const customers = Array.from({ length: 5000 }, (_, i) => `shop-${i + 1}`);

function cellOf(name: string, cells: number): number {
  const number = BigInt("0x" + createHash("sha256").update(name).digest("hex"));
  return Number(number % BigInt(cells));
}

const wide = (n: number, width: number): string => String(n).padStart(width);

for (const cells of [1, 10, 50]) {
  const size: number[] = Array(cells).fill(0);
  for (const name of customers) size[cellOf(name, cells)]++;
  const hit = size[cellOf("shop-777", cells)];
  console.log(`${wide(cells, 2)} cells: smallest ${wide(Math.min(...size), 4)}, largest ${wide(Math.max(...size), 4)} customers`);
  console.log(`          shop-777 is poisonous and takes down ${wide(hit, 4)} of 5000 = ${(100 * hit / 5000).toFixed(1)}%`);
}
