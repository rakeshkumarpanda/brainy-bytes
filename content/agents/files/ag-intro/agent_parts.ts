// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx agent_parts.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// The same six parts in TypeScript. The types make each part easy to see.
type Action = { tool: string; args: Record<string, string> } | { final: string };
type Tool = (args: Record<string, string>) => string;

const fares: Record<string, number> = { "Deccan Express": 420, Intercity: 375, Pragati: 390 };

const tools: Record<string, Tool> = {
  search_trains: () => JSON.stringify(fares),
  book_ticket: (a) => "booked " + a.train,
};

function model(memory: string[]): Action {
  if (memory.length === 0) return { tool: "search_trains", args: { day: "Friday" } };
  if (memory.length === 1) {
    const all = JSON.parse(memory[0]) as Record<string, number>;
    const cheapest = Object.keys(all).reduce((a, b) => (all[a] <= all[b] ? a : b));
    return { tool: "book_ticket", args: { train: cheapest } };
  }
  return { final: "Done: " + memory[memory.length - 1] };
}

const memory: string[] = [];
for (let step = 1; step <= 5; step++) {
  const act = model(memory);
  if ("final" in act) {
    console.log("final answer:", act.final);
    break;
  }
  const result = tools[act.tool](act.args);
  memory.push(result);
  console.log(`step ${step}: ${act.tool} -> ${result}`);
}
