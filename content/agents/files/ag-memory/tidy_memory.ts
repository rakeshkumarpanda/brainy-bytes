// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx tidy_memory.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Keep memory tidy: update a fact instead of adding a duplicate, and forget items that have expired.
type Item = { key: string; value: string; savedDay: number; ttlDays: number };
const memory = new Map<string, Item>();

function save(key: string, value: string, day: number, ttlDays = 90): string {
  const old = memory.get(key);
  memory.set(key, { key, value, savedDay: day, ttlDays });
  return old ? `updated ${key}: "${old.value}" -> "${value}"` : `saved ${key}`;
}

function sweep(today: number): string[] {
  const gone: string[] = [];
  for (const [k, it] of memory) if (today - it.savedDay > it.ttlDays) { memory.delete(k); gone.push(k); }
  return gone;
}

console.log(save("exam", "class 10 boards in March", 1));
console.log(save("exam", "class 10 boards on 2 March", 20));
console.log(save("mood_today", "tired", 20, 1));
console.log("expired:", sweep(25), "| left:", [...memory.keys()]);
