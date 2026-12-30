// 1.1 What happens when you open a link
// Program "journey" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node journey.ts (Node.js 22.18 or newer).

// One request, hop by hop. Change the numbers and see where the time goes.
const rtt = 40;                          // ms for one round trip between you and the server
const dnsCached: boolean = false;        // does the browser already know the address
const reuse: boolean = false;            // is a connection to the server already open
const cacheHit: boolean = false;         // is the answer already in the cache

type Hop = { name: string; ms: number; network?: boolean };

const hops: Hop[] = [];
if (!dnsCached) {
  hops.push({ name: "DNS lookup", ms: rtt + 20, network: true });
}
if (!reuse) {
  hops.push({ name: "TCP connect", ms: rtt, network: true });
  hops.push({ name: "TLS 1.3 handshake", ms: rtt, network: true });
}
hops.push({ name: "request travels out", ms: rtt / 2, network: true });
hops.push({ name: "load balancer and app code", ms: 6 });
hops.push({ name: "cache lookup", ms: 1 });
if (!cacheHit) {
  hops.push({ name: "database query", ms: 10 });
}
hops.push({ name: "response travels back", ms: rtt / 2, network: true });

let total = 0, network = 0;
for (const hop of hops) {
  total += hop.ms;
  if (hop.network) network += hop.ms;
  console.log(`${hop.name.padEnd(28)} ${hop.ms.toFixed(0).padStart(5)} ms   running total ${total.toFixed(0).padStart(5)} ms`);
}
console.log(`network share ${(100 * network / total).toFixed(0)}% of ${total.toFixed(0)} ms`);
