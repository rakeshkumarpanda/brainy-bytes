// 2.1 Load balancers, proxies and gateways
// Program "sink" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node sink.ts (Node.js 22.18 or newer).

// Four servers, one of them broken. It answers every request with an error, and it does so very quickly.
type Rule = "round robin" | "least connections";

function simulate(rule: Rule, eject = false): number {
  let busy: number[][] = [[], [], [], []];     // finish times of the open requests on each server
  let strikes = 0, errors = 0, turn = 0;
  let out = false;                             // has the broken server been taken out
  for (let i = 0; i < 2000; i++) {
    const now = i * 5;                         // a request arrives every 5 ms
    busy = busy.map(open => open.filter(end => end > now));
    const pool = out ? [0, 1, 2] : [0, 1, 2, 3];
    let s: number;
    if (rule === "round robin") {
      s = pool[turn % pool.length];
      turn += 1;
    } else {
      s = pool.reduce((best, k) => busy[k].length < busy[best].length ? k : best);
    }
    if (s === 3) {                             // the broken one: an error after 2 ms
      busy[s].push(now + 2);
      errors += 1;
      strikes += 1;
      if (eject && strikes === 5) out = true;  // five errors in a row
    } else {                                   // a healthy one: a good answer after 100 ms
      busy[s].push(now + 100);
    }
  }
  return errors;
}

for (const rule of ["round robin", "least connections"] as const) {
  const percent = (simulate(rule) / 2000 * 100).toFixed(0);
  console.log(`${rule.padEnd(18)} ${percent.padStart(3)}% of the users get an error`);
}
console.log("least connections, server removed after 5 errors:", simulate("least connections", true), "errors in total");
