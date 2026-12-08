// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx saga.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A saga: run steps in order, and if one fails for good, run the compensating steps in reverse.
type Step = { name: string; run: () => boolean; undo: () => string };

function saga(steps: Step[]): string[] {
  const log: string[] = [];
  const done: Step[] = [];
  for (const s of steps) {
    if (s.run()) { log.push(`done ${s.name}`); done.push(s); continue; }
    log.push(`FAILED ${s.name}`);
    for (const d of done.reverse()) log.push(d.undo());
    return log;
  }
  return log;
}

const hotelFull = true;
console.log(saga([
  { name: "book train", run: () => true, undo: () => "undo: cancel train, refund 750" },
  { name: "book hotel", run: () => !hotelFull, undo: () => "undo: cancel hotel" },
  { name: "charge card", run: () => true, undo: () => "undo: refund card" },
]).join("\n"));
