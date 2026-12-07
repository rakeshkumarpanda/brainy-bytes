// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx choose.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// The same decision in TypeScript. A union type lists every possible design.
type Design = "single call" | "workflow" | "workflow with routing" | "agent with approval" | "autonomous agent";
type Known = "yes" | "mostly" | "no";

function choose(steps: number, known: Known, costly: boolean): Design {
  if (steps === 1) return "single call";
  if (known === "yes") return "workflow";
  if (known === "mostly") return "workflow with routing";
  return costly ? "agent with approval" : "autonomous agent";
}

const cases: [string, number, Known, boolean][] = [
  ["Summarise one PDF", 1, "yes", false],
  ["Onboard a new employee in 5 systems", 5, "yes", true],
  ["Plan a 3 day trip within budget", 8, "no", true],
];
for (const [task, n, k, c] of cases) console.log(`${task.padEnd(36)} -> ${choose(n, k, c)}`);
