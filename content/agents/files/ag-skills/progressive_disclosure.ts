// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx progressive_disclosure.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Progressive disclosure: count how many tokens each level puts into the context.
type Skill = { name: string; description: string; bodyTokens: number; refs: Record<string, number> };

const skills: Skill[] = [
  { name: "xlsx-charts", description: "Charts and summaries from spreadsheets", bodyTokens: 1800, refs: { "currency.md": 900 } },
  { name: "pdf-forms", description: "Fill in and read PDF forms", bodyTokens: 2200, refs: { "fields.md": 1500 } },
  { name: "release-notes", description: "Release notes from merged pull requests", bodyTokens: 1200, refs: {} },
];
const META = 100;

function contextFor(task: string, needRef?: string): number {
  let tokens = skills.length * META;
  const hit = skills.find((s) => s.description.toLowerCase().split(" ").some((w) => w.length > 3 && task.toLowerCase().includes(w)));
  if (!hit) return tokens;
  tokens += hit.bodyTokens;
  if (needRef && hit.refs[needRef]) tokens += hit.refs[needRef];
  return tokens;
}

console.log("no match:", contextFor("what is the capital of Peru"));
console.log("chart task:", contextFor("make charts from this spreadsheet"));
console.log("chart task with currency rules:", contextFor("make charts from this spreadsheet", "currency.md"));
console.log("everything up front:", skills.reduce((t, s) => t + META + s.bodyTokens + Object.values(s.refs).reduce((a, b) => a + b, 0), 0));
