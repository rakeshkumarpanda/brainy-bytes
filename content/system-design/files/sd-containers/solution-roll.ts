// 7.6 Containers and Kubernetes from zero
// Assignment: One step of a rolling update. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-roll.ts (Node.js 22.18 or newer).

function nextStep(wanted: number, surge: number, missing: number, old: number, newReady: number, newStarting: number): [number, number] {
  const stop = Math.max(0, Math.min(old, old + newReady - (wanted - missing)));
  const left = old - stop;
  const fresh = newReady + newStarting;
  const start = Math.min(wanted - fresh, wanted + surge - left - fresh);
  return [stop, Math.max(0, start)];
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
  await bbCheck("nextStep(4, 1, 0, 4, 0, 0)", "[0,1]", () => nextStep(4, 1, 0, 4, 0, 0));
  await bbCheck("nextStep(4, 1, 0, 4, 0, 1)", "[0,0]", () => nextStep(4, 1, 0, 4, 0, 1));
  await bbCheck("nextStep(4, 1, 0, 4, 1, 0)", "[1,1]", () => nextStep(4, 1, 0, 4, 1, 0));
  await bbCheck("nextStep(4, 0, 1, 4, 0, 0)", "[1,1]", () => nextStep(4, 0, 1, 4, 0, 0));
  await bbCheck("nextStep(4, 1, 0, 1, 4, 0)", "[1,0]", () => nextStep(4, 1, 0, 1, 4, 0));
}
bbMain();
