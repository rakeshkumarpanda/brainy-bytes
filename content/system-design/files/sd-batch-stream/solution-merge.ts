// 5.4 Batch and stream processing
// Assignment: A join with two fingers. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-merge.ts (Node.js 22.18 or newer).

type Row = [key: number, value: string];

function mergeJoin(left: Row[], right: Row[]): [key: number, left: string, right: string][] {
  const result: [number, string, string][] = [];
  let i = 0, j = 0;
  while (i < left.length && j < right.length) {
    const key = left[i][0];
    if (key < right[j][0]) {
      i += 1;
    } else if (key > right[j][0]) {
      j += 1;
    } else {
      const group: string[] = [];
      while (j < right.length && right[j][0] === key) group.push(right[j++][1]);
      while (i < left.length && left[i][0] === key) {
        const mine = left[i++][1];
        for (const value of group) result.push([key, mine, value]);
      }
    }
  }
  return result;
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
  await bbCheck("mergeJoin([[1, \"a\"], [2, \"b\"]], [[1, \"x\"], [3, \"z\"]])", "[[1,\"a\",\"x\"]]", () => mergeJoin([[1, "a"], [2, "b"]], [[1, "x"], [3, "z"]]));
  await bbCheck("mergeJoin([[1, \"a\"], [1, \"b\"]], [[1, \"x\"], [1, \"y\"]])", "[[1,\"a\",\"x\"],[1,\"a\",\"y\"],[1,\"b\",\"x\"],[1,\"b\",\"y\"]]", () => mergeJoin([[1, "a"], [1, "b"]], [[1, "x"], [1, "y"]]));
  await bbCheck("mergeJoin([[2, \"a\"]], [[1, \"x\"], [2, \"y\"], [2, \"z\"], [5, \"q\"]])", "[[2,\"a\",\"y\"],[2,\"a\",\"z\"]]", () => mergeJoin([[2, "a"]], [[1, "x"], [2, "y"], [2, "z"], [5, "q"]]));
  await bbCheck("mergeJoin([], [[1, \"x\"]])", "[]", () => mergeJoin([], [[1, "x"]]));
  await bbCheck("mergeJoin([[1, \"a\"], [3, \"c\"], [3, \"d\"]], [[2, \"x\"], [3, \"y\"]])", "[[3,\"c\",\"y\"],[3,\"d\",\"y\"]]", () => mergeJoin([[1, "a"], [3, "c"], [3, "d"]], [[2, "x"], [3, "y"]]));
}
bbMain();
