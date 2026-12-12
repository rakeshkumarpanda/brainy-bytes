// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx plan.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A twelve week plan through this subject, two hours on weekdays and a project day at the weekend.
const sections = [
  { name: "Foundations", weeks: 1 }, { name: "Tool use", weeks: 2 }, { name: "Model Context Protocol", weeks: 2 },
  { name: "Agent design", weeks: 2 }, { name: "Multi agent systems", weeks: 2 }, { name: "Evaluation and production", weeks: 3 },
];

let week = 1;
for (const s of sections) {
  const end = week + s.weeks - 1;
  console.log(`weeks ${String(week).padStart(2)}-${String(end).padStart(2)}: ${s.name}`);
  week = end + 1;
}
console.log(`total: ${week - 1} weeks, then build and publish two portfolio projects`);
