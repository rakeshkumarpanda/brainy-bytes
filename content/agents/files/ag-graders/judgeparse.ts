// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx judgeparse.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Never trust a judge's output blindly: parse it, check every score is in range, and fail loudly if not.
type Scores = { correct: number; clear: number; kind: number; reason: string };

function parseJudge(raw: string): Scores | string {
  let data: unknown;
  try { data = JSON.parse(raw); } catch { return "not JSON"; }
  const s = data as Partial<Scores>;
  for (const key of ["correct", "clear", "kind"] as const) {
    const v = s[key];
    if (typeof v !== "number" || v < 1 || v > 5) return `bad ${key}: ${String(v)}`;
  }
  return s as Scores;
}

console.log(parseJudge('{"correct": 5, "clear": 2, "kind": 3, "reason": "curt"}'));
console.log(parseJudge('{"correct": 9, "clear": 2, "kind": 3, "reason": "?"}'));
console.log(parseJudge("Sure! Here is my score: 4"));
