// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx leaderboard.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Reading a leaderboard fairly: same scaffold? how many tasks? what did it cost?
type Entry = { agent: string; score: number; tasks: number; scaffold: string; dollarsPerTask: number };

const board: Entry[] = [
  { agent: "Agent X", score: 0.71, tasks: 500, scaffold: "custom, 200 steps", dollarsPerTask: 2.4 },
  { agent: "Agent Y", score: 0.68, tasks: 500, scaffold: "standard, 50 steps", dollarsPerTask: 0.3 },
  { agent: "Agent Z", score: 0.74, tasks: 40, scaffold: "standard, 50 steps", dollarsPerTask: 0.5 },
];

const bar = (e: Entry) => 1.96 * Math.sqrt((e.score * (1 - e.score)) / e.tasks);

for (const e of board) {
  const notes: string[] = [];
  if (e.tasks < 100) notes.push(`only ${e.tasks} tasks, +/-${(bar(e) * 100).toFixed(0)} pts`);
  if (!e.scaffold.startsWith("standard")) notes.push("different scaffold");
  notes.push(`${(e.score / e.dollarsPerTask).toFixed(2)} solved per dollar`);
  console.log(`${e.agent} ${(e.score * 100).toFixed(0)}%: ${notes.join(", ")}`);
}
