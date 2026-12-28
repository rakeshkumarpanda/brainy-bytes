// 8.8 Design video streaming and file sync
// Assignment: A player that never stands still if it can. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-player.ts (Node.js 22.18 or newer).

function player(line: number[], sizes: number[]): [number[], number] {
  const chosen: number[] = [];
  let still = 0, buffer = 0;
  for (const [n, speed] of line.entries()) {
    const fits = n > 0 ? sizes.filter((s) => s <= 0.8 * line[n - 1]) : [];
    const size = fits.length > 0 ? Math.max(...fits) : Math.min(...sizes);
    chosen.push(size);
    if (n > 0) {
      const load = 4 * size / speed;
      still += Math.max(0, load - buffer);
      buffer = Math.max(0, buffer - load);
    }
    buffer += 4;
  }
  return [chosen, Math.round(still * 10) / 10];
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
