// 5.4 Batch and stream processing
// Program "watermark" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node watermark.ts (Node.js 22.18 or newer).

const EVENTS: [source: string, minute: number, rupees: number][] = [
  ["A", 1, 5], ["B", 2, 1], ["A", 4, 2], ["A", 7, 3], ["B", 6, 4], ["A", 12, 1],
  ["B", 3, 8], ["B", 11, 2], ["A", 9, 6], ["B", 16, 1], ["A", 17, 1],
];
const SIZE = 5;

/** slack: how far a source may be out of order. allowed: how long a closed window can still be corrected. */
function run(slack: number, allowed: number): [out: string[], dropped: number] {
  const seen: Record<string, number> = { A: 0, B: 0 };
  const open = new Map<number, number>(), closed = new Set<number>(), out: string[] = [];
  let dropped = 0, mark = 0;
  for (const [source, minute, rupees] of EVENTS) {
    const start = minute - minute % SIZE;
    if (start + SIZE + allowed <= mark) {
      dropped += rupees;                                   // nobody waits for this window any more
    } else {
      open.set(start, (open.get(start) ?? 0) + rupees);
      if (closed.has(start)) out.push(`${start}: corrected to ${open.get(start)}`);
    }
    seen[source] = Math.max(seen[source], minute);
    mark = Math.max(mark, Math.min(...Object.values(seen)) - slack);       // the slowest source decides
    for (const s of [...open.keys()].sort((a, b) => a - b)) {
      if (s + SIZE <= mark && !closed.has(s)) {
        closed.add(s);
        out.push(`${s}: ${open.get(s)}`);
      }
    }
  }
  return [out, dropped];
}

for (const [slack, allowed] of [[0, 0], [4, 0], [0, 5]]) {
  const [out, dropped] = run(slack, allowed);
  console.log(`slack ${slack}, allowed lateness ${allowed}:`, out.join(", "), "| dropped", dropped);
}
