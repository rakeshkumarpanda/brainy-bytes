// 8.8 Design video streaming and file sync
// Assignment: A player that never stands still if it can. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-player.ts (Node.js 22.18 or newer).

function player(line: number[], sizes: number[]): [number[], number] {
  // your code here
  return [[], 0];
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
  await bbCheck("player([7, 7, 1], [1, 2.5, 5])", "[[1,5,5],14.9]", () => player([7, 7, 1], [1, 2.5, 5]));
  await bbCheck("player([5, 5, 2, 1], [1, 2.5, 5])", "[[1,2.5,2.5,1],0]", () => player([5, 5, 2, 1], [1, 2.5, 5]));
  await bbCheck("player([1, 1, 1], [2, 4])", "[[2,2,2],8]", () => player([1, 1, 1], [2, 4]));
}
bbMain();
