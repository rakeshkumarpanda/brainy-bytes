// 8.2 News feed and notifications
// Assignment: A page out of sorted lists. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-page.ts (Node.js 22.18 or newer).

// The bookmark is null where the task says None
function page(lists: number[][], size: number, before: number | null = null): [number[], number | null] {
  const all = [...new Set(lists.flat())]                       // a Set keeps each number once
    .filter((n) => before === null || n < before)
    .sort((a, b) => b - a);
  const out = all.slice(0, size);
  return [out, all.length > size ? out[size - 1] : null];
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
  await bbCheck("page([[98, 91, 80], [95, 90], [99, 70]], 4)", "[[99,98,95,91],91]", () => page([[98, 91, 80], [95, 90], [99, 70]], 4));
  await bbCheck("page([[98, 91, 80], [95, 90], [99, 70]], 4, 91)", "[[90,80,70],null]", () => page([[98, 91, 80], [95, 90], [99, 70]], 4, 91));
  await bbCheck("page([[5, 4, 3], [5, 4]], 2)", "[[5,4],4]", () => page([[5, 4, 3], [5, 4]], 2));
  await bbCheck("page([[5, 4], [5, 4]], 2)", "[[5,4],null]", () => page([[5, 4], [5, 4]], 2));
  await bbCheck("page([], 3)", "[[],null]", () => page([], 3));
}
bbMain();
