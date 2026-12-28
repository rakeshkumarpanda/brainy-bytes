// 8.6 Design ticket booking and flash sales
// Assignment: Who still has a chance. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-line.ts (Node.js 22.18 or newer).

function line(tickets: number, basket: number, share: number, number: number, perMinute: number): [boolean, number] {
  const last = tickets / basket / share;
  if (number > last) return [false, 0];
  return [true, Math.ceil(number / perMinute)];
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
  await bbCheck("line(60000, 2.5, 0.6, 5120, 3000)", "[true,2]", () => line(60000, 2.5, 0.6, 5120, 3000));
  await bbCheck("line(60000, 2.5, 0.6, 40001, 3000)", "[false,0]", () => line(60000, 2.5, 0.6, 40001, 3000));
  await bbCheck("line(100, 1, 0.5, 200, 50)", "[true,4]", () => line(100, 1, 0.5, 200, 50));
  await bbCheck("line(100, 1, 0.5, 201, 50)", "[false,0]", () => line(100, 1, 0.5, 201, 50));
}
bbMain();
