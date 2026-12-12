// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx brief.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Check a worker brief before sending it. Vague briefs caused duplicated work and gaps.
type Brief = { goal: string; format: string; tools: string[]; boundary: string };

function problems(b: Brief): string[] {
  const out: string[] = [];
  if (b.goal.split(" ").length < 6) out.push("goal too vague");
  if (!b.format) out.push("no output format");
  if (b.tools.length === 0) out.push("no tools named");
  if (!b.boundary) out.push("no boundary: may overlap other workers");
  return out;
}

async function runAll(briefs: Brief[]): Promise<string[]> {
  const jobs = briefs.map(async (b, i) => {
    const p = problems(b);
    return p.length ? `worker ${i + 1} NOT sent: ${p.join(", ")}` : `worker ${i + 1} done: ${b.goal}`;
  });
  return Promise.all(jobs);
}

runAll([
  { goal: "Find on road prices of the top 3 scooters in Pune", format: "table with source links", tools: ["web_search"], boundary: "prices only" },
  { goal: "Research scooters", format: "", tools: [], boundary: "" },
]).then((lines) => console.log(lines.join("\n")));
