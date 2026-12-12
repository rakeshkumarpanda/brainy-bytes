// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx evaluator_optimiser.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Evaluator and optimiser: a generator drafts, an evaluator checks clear criteria, repeat until it passes.
type Verdict = { pass: boolean; feedback: string[] };

function generate(round: number, feedback: string[]): string {
  const base = "Save water: turn off the tap while brushing";
  const extra = feedback.includes("add a number") ? " and save up to 6 litres a minute" : "";
  const end = feedback.includes("end with an action") ? ". Try it tonight!" : ".";
  return round === 1 ? base + "." : base + extra + end;
}

function evaluate(text: string): Verdict {
  const feedback: string[] = [];
  if (!/\d/.test(text)) feedback.push("add a number");
  if (!text.endsWith("!")) feedback.push("end with an action");
  if (text.length > 90) feedback.push("make it shorter");
  return { pass: feedback.length === 0, feedback };
}

let draft = "", verdict: Verdict = { pass: false, feedback: [] };
for (let round = 1; round <= 3 && !verdict.pass; round++) {
  draft = generate(round, verdict.feedback);
  verdict = evaluate(draft);
  console.log(`round ${round}: ${verdict.pass ? "PASS" : "fix: " + verdict.feedback.join(", ")} | ${draft}`);
}
