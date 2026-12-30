// 8.7 Design payments, a wallet and a stock exchange
// Program "recon" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node recon.ts (Node.js 22.18 or newer).

// In the evening we compare our own book with the file of the bank, line by line.
const ours = new Map([["p1", 45000], ["p2", 12000], ["p3", 8000], ["p4", 30000], ["p5", 2500]]);   // payment -> paise
const bank: [ref: string, amount: number][] = [["p1", 45000], ["p2", 12000], ["p4", 3000], ["p5", 2500], ["p5", 2500], ["p9", 7000]];

const seen = new Map<string, number[]>();
for (const [ref, amount] of bank) seen.set(ref, [...(seen.get(ref) ?? []), amount]);

for (const ref of [...new Set([...ours.keys(), ...seen.keys()])].sort()) {
  const mine = ours.get(ref), theirs = seen.get(ref) ?? [];
  if (theirs.length === 1 && theirs[0] === mine) continue;   // the normal case, nothing to do
  let what = "different amount";
  if (mine === undefined) what = "the bank has it, we do not";
  else if (theirs.length === 0) what = "we have it, the bank does not";
  else if (theirs.length > 1) what = "charged more than once";
  console.log(`${ref}: ours ${mine ?? "none"}, bank [${theirs.join(", ")}]: ${what}`);
}

const sum = (amounts: Iterable<number>) => [...amounts].reduce((a, b) => a + b, 0);
console.log("our total", sum(ours.values()), " bank total", sum(bank.map(([, amount]) => amount)));
