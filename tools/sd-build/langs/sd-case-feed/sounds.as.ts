//== starter
type Event = [second: number, id: string, kind: string];

function sounds(events: Event[], off: Set<string>, limit: number): string[] {
  // your code here
  return [];
}
//== solution
type Event = [second: number, id: string, kind: string];

function sounds(events: Event[], off: Set<string>, limit: number): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  let counted: number[] = [];                        // the seconds of the sounds that count
  for (const [second, id, kind] of events) {
    if (seen.has(id) || off.has(kind)) continue;
    seen.add(id);
    if (kind === "order") {
      out.push(id);
      continue;
    }
    counted = counted.filter((s) => s > second - 3600);
    if (counted.length < limit) {
      counted.push(second);
      out.push(id);
    }
  }
  return out;
}
//== tests
sounds([[0, "a", "comment"], [5, "a", "comment"], [9, "b", "ad"]], new Set(["ad"]), 2)
sounds([[0, "a", "reply"], [10, "b", "reply"], [20, "c", "order"], [30, "d", "reply"]], new Set(), 2)
sounds([[0, "a", "reply"], [3600, "b", "reply"]], new Set(), 1)
sounds([[0, "a", "reply"], [3599, "b", "reply"], [3601, "c", "reply"]], new Set(), 1)
