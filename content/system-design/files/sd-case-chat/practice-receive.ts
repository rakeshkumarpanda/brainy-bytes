// 8.3 Chat and presence
// Assignment: A phone that notices holes. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-receive.ts (Node.js 22.18 or newer).

// Returns the numbers that were shown, the new have, and the missing numbers.
function receive(have: number, incoming: number[]): [number[], number, number[]] {
  // your code here
  return [[], have, []];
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
  await bbCheck("receive(50, [51, 52, 53])", "[[51,52,53],53,[]]", () => receive(50, [51, 52, 53]));
  await bbCheck("receive(50, [52, 51, 52, 54])", "[[51,52],52,[53]]", () => receive(50, [52, 51, 52, 54]));
  await bbCheck("receive(50, [49, 50])", "[[],50,[]]", () => receive(50, [49, 50]));
  await bbCheck("receive(0, [3, 2, 5])", "[[],0,[1,4]]", () => receive(0, [3, 2, 5]));
  await bbCheck("receive(0, [3, 2, 1])", "[[1,2,3],3,[]]", () => receive(0, [3, 2, 1]));
}
bbMain();
