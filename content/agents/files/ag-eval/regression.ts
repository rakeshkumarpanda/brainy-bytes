// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx regression.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Regression check: compare last week's eval run with today's and list tasks that got worse.
type Run = Record<string, number>;      // task id -> pass rate from 0 to 1

const lastWeek: Run = { refund: 1.0, address: 0.9, no_refund: 0.8, cancel: 0.7 };
const today: Run = { refund: 1.0, address: 0.6, no_refund: 0.9, cancel: 0.7 };

function regressions(before: Run, after: Run, tolerance: number): string[] {
  const out: string[] = [];
  for (const id of Object.keys(before)) {
    const drop = before[id] - (after[id] ?? 0);
    if (drop > tolerance) out.push(`${id}: ${before[id]} -> ${after[id]}`);
  }
  return out;
}

const bad = regressions(lastWeek, today, 0.1);
console.log(bad.length ? "REGRESSED\n" + bad.join("\n") : "no regressions");
