// 8.11 Design a distributed key value store
// Assignment: Compare two copies through a tree. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-trees.ts (Node.js 22.18 or newer).

function tree(level: string[]): string[][] {
  const levels = [level];
  while (level.length > 1) {
    const above: string[] = [];
    for (let i = 0; i < level.length; i += 2) above.push(`(${level[i]}${level[i + 1]})`);
    level = above;
    levels.unshift(level);
  }
  return levels;
}

function compare(a: string[], b: string[]): [boxes: number[], compared: number] {
  const other = tree(b);
  let look = [0], bad: number[] = [], compared = 0;
  for (const [depth, level] of tree(a).entries()) {
    compared += look.length;
    bad = look.filter((i) => level[i] !== other[depth][i]);
    look = bad.flatMap((i) => [2 * i, 2 * i + 1]);
  }
  return [bad, compared];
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
  await bbCheck("compare([...\"abcdefgh\"], [...\"abcdXfgh\"])", "[[4],7]", () => compare([..."abcdefgh"], [..."abcdXfgh"]));
  await bbCheck("compare([...\"abcdefgh\"], [...\"abcdefgh\"])", "[[],1]", () => compare([..."abcdefgh"], [..."abcdefgh"]));
  await bbCheck("compare([...\"abcd\"], [...\"Xbcd\"])", "[[0],5]", () => compare([..."abcd"], [..."Xbcd"]));
  await bbCheck("compare([...\"abcd\"], [...\"XbcY\"])", "[[0,3],7]", () => compare([..."abcd"], [..."XbcY"]));
  await bbCheck("compare([\"a\"], [\"b\"])", "[[0],1]", () => compare(["a"], ["b"]));
}
bbMain();
