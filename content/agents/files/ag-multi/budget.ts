// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx budget.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Context budget: how full does each agent's window get? One agent holds everything, a team splits it.
const WINDOW = 200_000;            // tokens one agent can see at once
const BASE = 8_000;                // instructions and the question
const PER_PART = 45_000;           // search results and pages for one part
const SUMMARY = 2_000;             // what a helper sends back

function single(parts: number): number[] {
  return [BASE + parts * PER_PART];
}

function team(parts: number): number[] {
  const lead = BASE + parts * SUMMARY;
  const helpers = Array.from({ length: parts }, () => BASE + PER_PART);
  return [lead, ...helpers];
}

for (const parts of [2, 5]) {
  for (const [name, use] of [["single", single(parts)], ["team", team(parts)]] as const) {
    const worst = Math.max(...use);
    const flag = worst > WINDOW ? "OVER the window" : `${Math.round((worst / WINDOW) * 100)}% at most`;
    console.log(`${parts} parts, ${name}: ${use.length} context(s), ${flag}`);
  }
}
