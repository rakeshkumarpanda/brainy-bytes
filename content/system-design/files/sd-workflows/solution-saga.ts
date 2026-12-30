// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: A saga that reports every call. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-saga.ts (Node.js 22.18 or newer).

// tries is null when the step has no undo
type Step = [name: string, ok: boolean, tries: number | null];

function saga(steps: Step[]): string[] {
  const calls: string[] = [];
  const done: Step[] = [];
  for (const step of steps) {
    const [name, ok] = step;
    calls.push(`do ${name}`);
    if (!ok) {
      for (const [old, , times] of done.reverse()) {
        if (times === null) calls.push(`person ${old}`);
        else calls.push(...Array<string>(times).fill(`undo ${old}`));
      }
      return calls;
    }
    done.push(step);
  }
  return calls;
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
  await bbCheck("saga([[\"flight\", true, 1], [\"hotel\", true, 1]])", "[\"do flight\",\"do hotel\"]", () => saga([["flight", true, 1], ["hotel", true, 1]]));
  await bbCheck("saga([[\"flight\", true, 1], [\"hotel\", true, 2], [\"car\", false, 1]])", "[\"do flight\",\"do hotel\",\"do car\",\"undo hotel\",\"undo hotel\",\"undo flight\"]", () => saga([["flight", true, 1], ["hotel", true, 2], ["car", false, 1]]));
  await bbCheck("saga([[\"mail\", true, null], [\"car\", false, 1]])", "[\"do mail\",\"do car\",\"person mail\"]", () => saga([["mail", true, null], ["car", false, 1]]));
  await bbCheck("saga([[\"flight\", false, 3], [\"hotel\", true, 1]])", "[\"do flight\"]", () => saga([["flight", false, 3], ["hotel", true, 1]]));
  await bbCheck("saga([])", "[]", () => saga([]));
  await bbCheck("saga([[\"a\", true, 1], [\"b\", true, null], [\"c\", true, 1], [\"d\", false, null]])", "[\"do a\",\"do b\",\"do c\",\"do d\",\"undo c\",\"person b\",\"undo a\"]", () => saga([["a", true, 1], ["b", true, null], ["c", true, 1], ["d", false, null]]));
}
bbMain();
