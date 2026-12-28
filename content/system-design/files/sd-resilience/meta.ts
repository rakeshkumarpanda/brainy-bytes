// 6.7 Resilience: when the neighbours are in trouble
// Program "meta" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node meta.ts (Node.js 22.18 or newer).

// The example of the HotOS paper: a database that can answer 300 requests per second, and an outage of 10 seconds.
const LIMIT = 300;

/** fresh: requests per second. budget: at most so many retries per second. push: second in which we let only 100 in. */
function day(fresh: number, { budget = Infinity, push = Infinity } = {}): string {
  let failed = 0;
  let backAt = 0;
  for (let second = 1; second <= 60; second++) {
    const gone = 11 <= second && second <= 20;                // the network is away
    const arriving = push <= second && second < push + 3 ? 100 : fresh;
    const demand = arriving + Math.min(failed, budget);
    const ok = !gone && demand <= LIMIT;                      // above the limit every answer is too late
    failed = ok ? 0 : arriving;                               // each failed request is repeated once
    if (second > 20 && ok && backAt === 0) backAt = second;
  }
  return backAt > 0 ? `works again in second ${backAt}` : "still down after 60 seconds";
}

for (const fresh of [140, 150, 160, 280]) {
  console.log(`${fresh} per second, every failure repeated once: ${day(fresh)}`);
}
console.log("280 per second, at most 15 retries per second:", day(280, { budget: 15 }));
console.log("280 per second, only 100 let in from second 40 to 42:", day(280, { push: 40 }));
