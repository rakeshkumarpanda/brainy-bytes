//@note Node.js has the hash in its module node:crypto. It has no sorted list with a binary search, so the search that bisect does in the Python version is written out here in a few lines.
// 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
import { createHash } from "node:crypto";

//@ A hash: the same text always gives the same number, and it looks random. The first 4 bytes are enough.
const h = (text: string) => createHash("sha256").update(text).digest().readUInt32BE(0);

const range = (n: number) => Array.from({ length: n }, (_, i) => i);
const users = range(1000).map(i => h(`user-${i}`));

function byModulo(n: number): number[] {
  //@ The simple rule: the remainder after dividing by the number of servers.
  return users.map(u => u % n);
}

function byRing(n: number, points: number): number[] {
  //@ Each server gets several points on the ring under different names.
  const ring = range(n).flatMap(s => range(points).map(p => ({ at: h(`server-${s}-${p}`), server: s })));
  ring.sort((a, b) => a.at - b.at);
  return users.map(u => {
    let low = 0, high = ring.length;         // the next point clockwise lies between low and high
    while (low < high) {
      const middle = (low + high) >> 1;
      if (ring[middle].at <= u) low = middle + 1;
      else high = middle;
    }
    //@ Now low is the next point clockwise. The remainder jumps over the top of the ring.
    return ring[low % ring.length].server;
  });
}

function report(name: string, before: number[], after: number[]): void {
  //@ Compare the server of each user before and after the change.
  const moved = before.filter((server, i) => server !== after[i]).length;
  const sizes = range(5).map(s => after.filter(server => server === s).length);
  const percent = (moved / users.length * 100).toFixed(0).padStart(3);
  console.log(`${name.padEnd(22)} moved ${percent}%   users per server [${sizes.join(", ")}]`);
}

report("hash modulo N", byModulo(4), byModulo(5));
report("ring, 1 point each", byRing(4, 1), byRing(5, 1));
report("ring, 100 points each", byRing(4, 100), byRing(5, 100));
