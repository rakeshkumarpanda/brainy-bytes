// 8.3 Chat and presence
// Assignment: The ticks of a group. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-ticks.ts (Node.js 22.18 or newer).

type Mark = [delivered: number, read: number];

function ticks(n: number, marks: Mark[]): string {
  if (marks.every(([, read]) => read >= n)) return "read";
  if (marks.every(([delivered]) => delivered >= n)) return "delivered";
  return "sent";
}

function merge(old: Mark, fresh: Mark): Mark {
  return [Math.max(old[0], fresh[0]), Math.max(old[1], fresh[1])];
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
  await bbCheck("ticks(5, [[7, 6], [5, 5]])", "\"read\"", () => ticks(5, [[7, 6], [5, 5]]));
  await bbCheck("ticks(5, [[7, 6], [5, 4]])", "\"delivered\"", () => ticks(5, [[7, 6], [5, 4]]));
  await bbCheck("ticks(5, [[7, 6], [4, 4]])", "\"sent\"", () => ticks(5, [[7, 6], [4, 4]]));
  await bbCheck("merge([5, 3], [4, 4])", "[5,4]", () => merge([5, 3], [4, 4]));
  await bbCheck("merge(merge([0, 0], [9, 9]), [2, 1])", "[9,9]", () => merge(merge([0, 0], [9, 9]), [2, 1]));
}
bbMain();
