// 2.1 Load balancers, proxies and gateways
// Program "pick" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node pick.ts (Node.js 22.18 or newer).

// The same nine requests, spread over three servers in two ways. Two of the requests are slow.
const work = [900, 50, 50, 900, 50, 50, 50, 50, 50];      // ms each request needs
const gap = 60;                                           // a new request arrives every 60 ms

type Rule = "round robin" | "least connections";
type Placed = { server: number; wait: number };

function spread(rule: Rule): Placed[] {
  let busy: number[][] = [[], [], []];                    // finish times of the open requests of each server
  let turn = 0;
  const row: Placed[] = [];
  work.forEach((ms, i) => {
    const now = i * gap;
    busy = busy.map(open => open.filter(end => end > now));      // finished requests leave
    let s: number;
    if (rule === "round robin") {
      s = turn % 3;
      turn += 1;
    } else {                                              // least connections, the first server wins a tie
      s = [0, 1, 2].reduce((best, k) => busy[k].length < busy[best].length ? k : best);
    }
    const start = Math.max(now, ...busy[s]);              // each server works on one request at a time
    busy[s].push(start + ms);
    row.push({ server: s + 1, wait: start - now });
  });
  return row;
}

const line = (numbers: number[]) => numbers.map(n => String(n).padStart(4)).join(" ");

for (const rule of ["round robin", "least connections"] as const) {
  const row = spread(rule);
  console.log(rule);
  console.log("  server :", line(row.map(r => r.server)));
  console.log("  wait ms:", line(row.map(r => r.wait)));
  console.log("  total waiting:", row.reduce((sum, r) => sum + r.wait, 0), "ms");
}
