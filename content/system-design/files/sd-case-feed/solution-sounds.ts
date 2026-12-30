// 8.2 News feed and notifications
// Assignment: Which events may ring. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-sounds.ts (Node.js 22.18 or newer).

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

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("sounds([[0, \"a\", \"comment\"], [5, \"a\", \"comment\"], [9, \"b\", \"ad\"]], new Set([\"ad\"]), 2)", "[\"a\"]", () => sounds([[0, "a", "comment"], [5, "a", "comment"], [9, "b", "ad"]], new Set(["ad"]), 2));
  await bbCheck("sounds([[0, \"a\", \"reply\"], [10, \"b\", \"reply\"], [20, \"c\", \"order\"], [30, \"d\", \"reply\"]], new Set(), 2)", "[\"a\",\"b\",\"c\"]", () => sounds([[0, "a", "reply"], [10, "b", "reply"], [20, "c", "order"], [30, "d", "reply"]], new Set(), 2));
  await bbCheck("sounds([[0, \"a\", \"reply\"], [3600, \"b\", \"reply\"]], new Set(), 1)", "[\"a\",\"b\"]", () => sounds([[0, "a", "reply"], [3600, "b", "reply"]], new Set(), 1));
  await bbCheck("sounds([[0, \"a\", \"reply\"], [3599, \"b\", \"reply\"], [3601, \"c\", \"reply\"]], new Set(), 1)", "[\"a\",\"c\"]", () => sounds([[0, "a", "reply"], [3599, "b", "reply"], [3601, "c", "reply"]], new Set(), 1));
}
bbMain();
