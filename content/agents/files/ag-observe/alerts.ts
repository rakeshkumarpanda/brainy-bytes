// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx alerts.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Turn traces into alerts: flag runs that are too slow, too costly, loop too long or hit errors.
type RunSummary = { id: string; secs: number; tokens: number; steps: number; errors: number };

const LIMITS = { secs: 20, tokens: 30_000, steps: 25 };

function alerts(r: RunSummary): string[] {
  const out: string[] = [];
  if (r.secs > LIMITS.secs) out.push(`slow (${r.secs} s)`);
  if (r.tokens > LIMITS.tokens) out.push(`costly (${r.tokens} tokens)`);
  if (r.steps > LIMITS.steps) out.push(`possible loop (${r.steps} steps)`);
  if (r.errors > 0) out.push(`${r.errors} tool error(s)`);
  return out;
}

const today: RunSummary[] = [
  { id: "run-101", secs: 5.2, tokens: 10_200, steps: 6, errors: 0 },
  { id: "run-102", secs: 30.0, tokens: 40_000, steps: 41, errors: 2 },
];
for (const r of today) {
  const a = alerts(r);
  console.log(r.id, a.length ? "ALERT: " + a.join(", ") : "ok");
}
