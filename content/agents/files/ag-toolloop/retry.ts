// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx retry.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Retry with exponential backoff, written as a reusable wrapper. A fake clock keeps the demo instant.
type Outcome = { status: number; body?: string };
const RETRYABLE = new Set([408, 429, 500, 502, 503, 504]);
let clock = 0;

function withRetry(attempts: Outcome[], maxTries = 4): string {
  for (let i = 0; i < Math.min(maxTries, attempts.length); i++) {
    const r = attempts[i];
    if (r.status === 200) return `ok after ${i + 1} tries at t=${clock}s: ${r.body}`;
    if (!RETRYABLE.has(r.status)) return `error ${r.status}: fix the request, do not retry`;
    const wait = Math.min(20, 2 ** i);
    clock += wait;
    console.log(`  status ${r.status}, wait ${wait}s`);
  }
  return "gave up after retries";
}

console.log(withRetry([{ status: 503 }, { status: 429 }, { status: 200, body: "3 hotels" }]));
console.log(withRetry([{ status: 422 }]));
