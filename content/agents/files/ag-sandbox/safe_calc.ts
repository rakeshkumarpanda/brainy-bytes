// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx safe_calc.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A tiny safe calculator for agent written expressions: a tokenizer and parser, never eval().
function calc(src: string): number {
  const tokens = src.match(/\d+(\.\d+)?|[-+*/()]/g) ?? [];
  if (tokens.join("") !== src.replace(/\s+/g, "")) throw new Error("only numbers and + - * / ( )");
  let i = 0;
  const peek = () => tokens[i];
  const next = () => tokens[i++];
  function factor(): number {
    const t = next();
    if (t === "(") { const v = expr(); next(); return v; }
    if (t === "-") return -factor();
    const n = Number(t);
    if (Number.isNaN(n)) throw new Error("unexpected " + t);
    return n;
  }
  function term(): number {
    let v = factor();
    while (peek() === "*" || peek() === "/") v = next() === "*" ? v * factor() : v / factor();
    return v;
  }
  function expr(): number {
    let v = term();
    while (peek() === "+" || peek() === "-") v = next() === "+" ? v + term() : v - term();
    return v;
  }
  return expr();
}

for (const s of ["3 * 45 + 2 * 12", "(120 + 340 + 90) / 3", "process.exit(1)"]) {
  try { console.log(s, "=", calc(s)); } catch (e) { console.log(s, "->", (e as Error).message); }
}
