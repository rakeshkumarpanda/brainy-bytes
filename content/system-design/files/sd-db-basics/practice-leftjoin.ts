// 3.1 Database basics for design
// Assignment: A left join with a lookup table. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-leftjoin.ts (Node.js 22.18 or newer).

function leftJoin(customers: [number, string][], orders: [number, number][]): [string, number | null][] {
  // your code here
  return [];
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
  await bbCheck("leftJoin([[1, \"Asha\"], [2, \"Bilal\"], [3, \"Chen\"]], [[100, 1], [101, 1], [102, 2]])", "[[\"Asha\",100],[\"Asha\",101],[\"Bilal\",102],[\"Chen\",null]]", () => leftJoin([[1, "Asha"], [2, "Bilal"], [3, "Chen"]], [[100, 1], [101, 1], [102, 2]]));
  await bbCheck("leftJoin([[5, \"Dina\"]], [])", "[[\"Dina\",null]]", () => leftJoin([[5, "Dina"]], []));
  await bbCheck("leftJoin([[1, \"A\"], [2, \"B\"]], [[9, 2], [8, 7], [7, 2]])", "[[\"A\",null],[\"B\",9],[\"B\",7]]", () => leftJoin([[1, "A"], [2, "B"]], [[9, 2], [8, 7], [7, 2]]));
  await bbCheck("leftJoin([], [[1, 1]])", "[]", () => leftJoin([], [[1, 1]]));
}
bbMain();
