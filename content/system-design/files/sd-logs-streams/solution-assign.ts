// 5.1 Logs, Kafka and brokers
// Assignment: Deal out the partitions, and move as few as possible. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-assign.ts (Node.js 22.18 or newer).

type Plan = Record<string, number[]>;          // member -> its partitions

function rebalance(old: Plan, members: string[], partitions: number): Plan {
  const rising = (a: number, b: number) => a - b;
  const base = Math.floor(partitions / members.length), extra = partitions % members.length;
  const plan: Plan = {};
  const free = new Set(Array.from({ length: partitions }, (_, p) => p));
  for (const [i, m] of members.entries()) {               // first everybody keeps what fits
    plan[m] = (old[m] ?? []).toSorted(rising).slice(0, base + (i < extra ? 1 : 0));
    for (const p of plan[m]) free.delete(p);
  }
  const rest = [...free];
  for (const [i, m] of members.entries()) {               // and then the free ones are dealt out
    while (plan[m].length < base + (i < extra ? 1 : 0)) plan[m].push(rest.shift()!);
    plan[m].sort(rising);
  }
  return plan;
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
  await bbCheck("rebalance({}, [\"a\"], 4)", "{\"a\":[0,1,2,3]}", () => rebalance({}, ["a"], 4));
  await bbCheck("rebalance({ a: [0, 1, 2, 3] }, [\"a\", \"b\"], 4)", "{\"a\":[0,1],\"b\":[2,3]}", () => rebalance({ a: [0, 1, 2, 3] }, ["a", "b"], 4));
  await bbCheck("rebalance({ a: [0, 1], b: [2, 3] }, [\"b\"], 4)", "{\"b\":[0,1,2,3]}", () => rebalance({ a: [0, 1], b: [2, 3] }, ["b"], 4));
  await bbCheck("rebalance({ a: [0, 1], b: [2, 3] }, [\"a\", \"b\", \"c\"], 4)", "{\"a\":[0,1],\"b\":[2],\"c\":[3]}", () => rebalance({ a: [0, 1], b: [2, 3] }, ["a", "b", "c"], 4));
  await bbCheck("rebalance({ a: [0], b: [1] }, [\"a\", \"b\", \"c\"], 2)", "{\"a\":[0],\"b\":[1],\"c\":[]}", () => rebalance({ a: [0], b: [1] }, ["a", "b", "c"], 2));
  await bbCheck("rebalance({ a: [0, 3], b: [1, 4], c: [2, 5] }, [\"a\", \"c\"], 6)", "{\"a\":[0,1,3],\"c\":[2,4,5]}", () => rebalance({ a: [0, 3], b: [1, 4], c: [2, 5] }, ["a", "c"], 6));
}
bbMain();
