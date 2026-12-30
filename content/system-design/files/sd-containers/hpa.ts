// 7.6 Containers and Kubernetes from zero
// Program "hpa" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node hpa.ts (Node.js 22.18 or newer).

// The rule of the Horizontal Pod Autoscaler, minute by minute. Each pod uses 1 percent of its request for each request per second.
const target = 60;                                    // percent of the requested processor time
const lowest = 2, highest = 20;
let pods = 3;
const traffic = [150, 180, 190, 420, 900, 900, 400, 120];     // requests per second in each minute

for (const [minute, rps] of traffic.entries()) {
  const use = rps / pods;                             // average percent for each pod
  const ratio = use / target;
  let want = Math.abs(ratio - 1) <= 0.1 ? pods : Math.ceil(pods * ratio);
  want = Math.max(lowest, Math.min(highest, want));
  console.log(`minute ${minute}: ${String(rps).padStart(4)} per second, ${String(pods).padStart(2)} pods at ${use.toFixed(0).padStart(4)}%, `
    + `ratio ${ratio.toFixed(2)}, next: ${String(want).padStart(2)} pods`);
  pods = want;
}
