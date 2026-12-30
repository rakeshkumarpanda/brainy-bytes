//@note Math.random cannot start from a seed, so a small generator called mulberry32 makes the random numbers. The same seed gives the same table in every run.
//@varies The random numbers are others than those of Python, so the counts differ a little and the conclusion is the same.
// 1,000 requests are placed on 1,000 servers. How full is the fullest server?
let state = 6;                                                 // the seed

function random(): number {                                    // mulberry32: a number from 0 up to 1
  state = (state + 0x6d2b79f5) | 0;
  let t = Math.imul(state ^ (state >>> 15), 1 | state);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
}
const randomBelow = (n: number) => Math.floor(random() * n);

const N = 1000;

function fullest(choices: number): { most: number; idle: number } {
  const load: number[] = new Array(N).fill(0);
  //@ One experiment: place N requests, each time looking at some random servers.
  for (let request = 0; request < N; request++) {
    let best = randomBelow(N);
    for (let look = 1; look < choices; look++) {
      const other = randomBelow(N);
      //@ Of the servers we looked at, take the one with the fewest requests.
      if (load[other] < load[best]) best = other;
    }
    load[best] += 1;
  }
  return { most: Math.max(...load), idle: load.filter(n => n === 0).length };
}

console.log("look at   fullest server (20 runs)   idle servers");
for (const choices of [1, 2, 3]) {
  const runs = Array.from({ length: 20 }, () => fullest(choices));
  const worst = runs.map(r => r.most);
  const idle = runs.reduce((sum, r) => sum + r.idle, 0) / runs.length;
  console.log(`${choices}         ${Math.min(...worst)} to ${Math.max(...worst)}                     ${(idle / N * 100).toFixed(0)}%`);
}

// Now the balancer sees only an old picture of the load. It is renewed after every 100 requests.
function biggestBurst(rule: "least busy" | "two choices"): number {
  let openNow: number[] = new Array(20).fill(0);
  let burst = 0;
  for (let round = 0; round < 50; round++) {
    const seen = openNow;                                      // the picture for the next 100 requests
    const got: number[] = new Array(20).fill(0);
    //@ All 100 requests of a round use the same old picture.
    for (let request = 0; request < 100; request++) {
      let s: number;
      if (rule === "least busy") {
        //@ Least busy: the lowest number in the old picture wins, for all 100 of them.
        s = seen.indexOf(Math.min(...seen));
      } else {
        const a = randomBelow(20);
        const b = (a + 1 + randomBelow(19)) % 20;              // another server than a
        //@ Two choices: two random servers, then one comparison in the same old picture.
        s = seen[a] <= seen[b] ? a : b;
      }
      got[s] += 1;
    }
    burst = Math.max(burst, ...got);
    openNow = openNow.map((n, i) => n + got[i]);
  }
  return burst;
}

console.log("20 servers, a fair burst would be 5 requests per server");
for (const rule of ["least busy", "two choices"] as const) {
  console.log(`  ${rule.padEnd(12)} biggest burst on one server: ${biggestBurst(rule)}`);
}
