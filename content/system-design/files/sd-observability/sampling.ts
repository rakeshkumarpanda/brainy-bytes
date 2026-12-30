// 7.1 Observability: seeing inside a running system
// Program "sampling" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node sampling.ts (Node.js 22.18 or newer).

// 200,000 made up requests. 0.1 percent fail and 0.5 percent are slow. Which ones do we still have tomorrow?
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

type Kind = "failed" | "slow" | "normal";
type Request = { kind: Kind; traceId: bigint };

const random = mulberry32(7);
const traceId = () => BigInt("0x" + Array.from({ length: 4 }, () => Math.floor(random() * 2 ** 32).toString(16).padStart(8, "0")).join(""));

const requests = Array.from({ length: 200_000 }, (): Request => {
  const luck = random();
  const kind = luck < 0.001 ? "failed" : luck < 0.006 ? "slow" : "normal";
  return { kind, traceId: traceId() };                         // the kind is known only at the end, the id at the start
});

function head({ traceId }: Request): boolean {
  return traceId % 100n === 0n;                                // 1 of 100, decided from the id alone
}

function tail({ kind, traceId }: Request): boolean {
  return kind !== "normal" || traceId % 100n === 0n;           // everything strange, and 1 of 100 of the rest
}

const count = (list: Request[], kind: Kind) => list.filter((r) => r.kind === kind).length;
const percent = (share: number, digits: number) => `${(100 * share).toFixed(digits)}%`;

console.log("rule   kept   of failed   of slow   of normal   share of all");
for (const rule of [head, tail]) {
  const kept = requests.filter(rule);
  const [failed, slow, normal] = (["failed", "slow", "normal"] as const).map((k) => `${count(kept, k)}/${count(requests, k)}`);
  console.log(`${rule.name}  ${kept.length.toLocaleString("en-US").padStart(6)}  ${failed.padStart(9)}  ${slow.padStart(9)}  ${normal.padStart(12)}   ${percent(kept.length / requests.length, 1)}`);
}

const kept = requests.filter(tail);
const bad = count(kept, "failed");
console.log(`counted naively, ${percent(bad / kept.length, 1)} of the kept traces failed`);
const share = bad / (bad + count(kept, "slow") + 100 * count(kept, "normal"));
console.log(`each normal one stands for 100, so the estimate is ${percent(share, 2)}`);
