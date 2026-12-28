// 4.5 Isolation anomalies and distributed transactions
// Assignment: Could they have run one after the other. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-circle.js (Node.js 22 or newer).

const share = (a, b) => [...a].some(row => b.includes(row));

function order(transactions) {
  const before = transactions.map(() => new Set());           // who must run before each one
  for (const [a, [reads, mine]] of transactions.entries()) {
    for (const [b, [, writes]] of transactions.entries()) {
      if (a === b) continue;
      if (share(mine, writes)) return null;
      if (share(reads, writes)) before[b].add(a);
    }
  }
  const result = [];
  while (result.length < transactions.length) {
    const next = before.findIndex((needs, i) => !result.includes(i) && [...needs].every(n => result.includes(n)));
    if (next < 0) return null;                                        // everybody waits for somebody else: a circle
    result.push(next);
  }
  return result;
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
  await bbCheck("order([[\"xy\", \"x\"], [\"xy\", \"y\"]])", "null", () => order([["xy", "x"], ["xy", "y"]]));
  await bbCheck("order([[\"y\", \"a\"], [\"z\", \"y\"], [\"\", \"z\"]])", "[0,1,2]", () => order([["y", "a"], ["z", "y"], ["", "z"]]));
  await bbCheck("order([[\"\", \"z\"], [\"z\", \"y\"], [\"y\", \"a\"]])", "[2,1,0]", () => order([["", "z"], ["z", "y"], ["y", "a"]]));
  await bbCheck("order([[\"a\", \"a\"], [\"b\", \"b\"]])", "[0,1]", () => order([["a", "a"], ["b", "b"]]));
  await bbCheck("order([[\"\", \"x\"], [\"\", \"x\"]])", "null", () => order([["", "x"], ["", "x"]]));
  await bbCheck("order([[\"b\", \"a\"], [\"c\", \"b\"], [\"a\", \"c\"]])", "null", () => order([["b", "a"], ["c", "b"], ["a", "c"]]));
}
bbMain();
