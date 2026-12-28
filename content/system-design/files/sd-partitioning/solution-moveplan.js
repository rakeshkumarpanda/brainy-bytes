// 3.6 Partitioning and sharding
// Assignment: Move as few boxes as possible. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-moveplan.js (Node.js 22 or newer).

function plan(table, machines) {
  const have = new Map(machines.map(m => [m, table[m]?.length ?? 0]));
  const total = Object.values(table).reduce((sum, boxes) => sum + boxes.length, 0);
  const base = Math.floor(total / machines.length), extra = total % machines.length;
  const lucky = machines.toSorted((a, b) => have.get(b) - have.get(a)).slice(0, extra);
  const target = new Map(machines.map(m => [m, base + (lucky.includes(m) ? 1 : 0)]));

  const spare = [];
  for (const [m, boxes] of Object.entries(table)) {
    for (const box of boxes.slice(target.get(m) ?? 0).reverse()) spare.push([box, m]);
  }
  const moves = [];
  for (const m of machines) {
    for (let missing = target.get(m) - have.get(m); missing > 0; missing--) {
      const [box, source] = spare.shift();
      moves.push([box, source, m]);
    }
  }
  return moves;
}

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("plan({ a: [0, 1, 2], b: [3, 4, 5] }, [\"a\", \"b\", \"c\"])", "[[2,\"a\",\"c\"],[5,\"b\",\"c\"]]", () => plan({ a: [0, 1, 2], b: [3, 4, 5] }, ["a", "b", "c"]));
  await bbCheck("plan({ a: [0, 1], b: [2, 3] }, [\"a\", \"b\"])", "[]", () => plan({ a: [0, 1], b: [2, 3] }, ["a", "b"]));
  await bbCheck("plan({ a: [0, 1], b: [2, 3], c: [4, 5] }, [\"a\", \"b\"])", "[[5,\"c\",\"a\"],[4,\"c\",\"b\"]]", () => plan({ a: [0, 1], b: [2, 3], c: [4, 5] }, ["a", "b"]));
  await bbCheck("plan({ a: [0, 1, 2, 3, 4], b: [] }, [\"a\", \"b\"])", "[[4,\"a\",\"b\"],[3,\"a\",\"b\"]]", () => plan({ a: [0, 1, 2, 3, 4], b: [] }, ["a", "b"]));
  await bbCheck("plan(Object.fromEntries([...\"abcdefgh\"].map((m, i) => [m, Array.from({ length: 15 }, (_, n) => i * 15 + n)])), [...\"abcdefghijkl\"]).length", "40", () => plan(Object.fromEntries([..."abcdefgh"].map((m, i) => [m, Array.from({ length: 15 }, (_, n) => i * 15 + n)])), [..."abcdefghijkl"]).length);
}
bbMain();
