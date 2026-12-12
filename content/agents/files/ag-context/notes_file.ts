// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx notes_file.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Structured note taking: the agent keeps a small notes file and rebuilds its context from it after a reset.
type Note = { kind: "decision" | "todo" | "fact"; text: string };
const notes: Note[] = [];

function remember(kind: Note["kind"], text: string): void {
  notes.push({ kind, text });
}

function freshContext(goal: string): string {
  const pick = (k: Note["kind"]) => notes.filter((n) => n.kind === k).map((n) => "- " + n.text).join("\n");
  return `Goal: ${goal}\nDecisions:\n${pick("decision")}\nOpen tasks:\n${pick("todo")}\nFacts:\n${pick("fact")}`;
}

remember("fact", "Build fails only on Node 20");
remember("decision", "Pin the lockfile, do not upgrade packages");
remember("todo", "Rerun the CI job after the fix");
console.log(freshContext("Fix the failing build"));
console.log("note characters:", freshContext("Fix the failing build").length);
