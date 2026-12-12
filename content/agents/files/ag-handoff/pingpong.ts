// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx pingpong.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Guard against handoff ping pong: two agents passing the customer back and forth forever.
type Name = "triage" | "billing" | "tech";
const wants: Record<Name, Name | null> = { triage: "billing", billing: "tech", tech: "billing" };

function route(start: Name, maxHandoffs: number): string[] {
  const log: string[] = [];
  let active: Name = start;
  for (let i = 0; i < maxHandoffs; i++) {
    const next = wants[active];
    if (next === null) return [...log, `${active} answers`];
    log.push(`${active} -> ${next}`);
    active = next;
  }
  return [...log, `stopped after ${maxHandoffs} handoffs: send to a person`];
}

console.log(route("triage", 4).join("\n"));
