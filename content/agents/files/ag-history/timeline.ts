// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx timeline.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A tiny timeline in TypeScript: group milestones by era and count them.
type Era = "classic" | "learning" | "llm" | "standards";
const events: { year: number; name: string; era: Era }[] = [
  { year: 1971, name: "STRIPS", era: "classic" },
  { year: 1995, name: "BDI agents", era: "classic" },
  { year: 2015, name: "DQN Atari", era: "learning" },
  { year: 2022, name: "ReAct", era: "llm" },
  { year: 2024, name: "MCP", era: "standards" },
  { year: 2025, name: "A2A", era: "standards" },
  { year: 2025, name: "Agentic AI Foundation", era: "standards" },
];
const byEra = new Map<Era, string[]>();
for (const e of events) byEra.set(e.era, [...(byEra.get(e.era) ?? []), `${e.year} ${e.name}`]);
for (const [era, list] of byEra) console.log(era.padEnd(10), list.join(", "));
