// 4.1 The trouble with distributed systems
// Program "phi" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node phi.ts (Node.js 22.18 or newer).

// The phi detector does not say dead or alive. It says how surprising the silence is.

/** Twice the share of a bell curve that lies beyond x. */
function erfc(x: number): number {
  if (x < 0) return 2 - erfc(-x);
  const t = 1 / (1 + x / 2);
  const factors = [0.17087277, -0.82215223, 1.48851587, -1.13520398, 0.27886807, -0.18628806, 0.09678418, 0.37409196, 1.00002368, -1.26551223];
  return t * Math.exp(factors.reduce((sum, f) => sum * t + f) - x * x);
}

function phi(silence: number, gaps: number[]): number {
  const average = (values: number[]) => values.reduce((a, b) => a + b) / values.length;
  const mean = average(gaps);
  let spread = Math.sqrt(average(gaps.map(g => (g - mean) ** 2)));
  spread = Math.max(spread, 50);                       // never believe that a line is perfect
  const later = 0.5 * erfc((silence - mean) / (spread * Math.SQRT2));
  return -Math.log10(later);                           // the logarithm of 0 is -Infinity, so phi becomes Infinity
}

const calm  = [1000, 990, 1010, 1005, 995, 1000, 1010, 990];  // ms between heartbeats, a good line
const shaky = [700, 1500, 900, 1300, 600, 1400, 1000, 1100];  // the same average, a bad line

console.log("silence   phi on the calm line   phi on the shaky line");
for (const silence of [1000, 1100, 1200, 1300, 1500, 2000, 2500]) {
  const a = phi(silence, calm), b = phi(silence, shaky);
  console.log(`${String(silence).padStart(5)} ms   ${a.toFixed(1).padStart(20)}   ${b.toFixed(1).padStart(21)}`);
}
