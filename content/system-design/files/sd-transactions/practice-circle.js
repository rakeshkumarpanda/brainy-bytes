// 4.5 Isolation anomalies and distributed transactions
// Assignment: Could they have run one after the other. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-circle.js (Node.js 22 or newer).

function order(transactions) {
  // your code here
  return transactions.map((_, i) => i);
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
