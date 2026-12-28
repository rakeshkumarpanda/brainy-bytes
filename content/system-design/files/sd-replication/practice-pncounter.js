// 3.5 Replication
// Assignment: A counter that can be merged. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-pncounter.js (Node.js 22 or newer).

              // plus and minus

function change(state, me, n) {
  // your code here
  return state;
}

function merge(a, b) {
  // your code here
  return a;
}

function value(state) {
  // your code here
  return 0;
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
  await bbCheck("value(change([{}, {}], \"a\", 5))", "5", () => value(change([{}, {}], "a", 5)));
  await bbCheck("value(change(change([{}, {}], \"a\", 5), \"a\", -7))", "-2", () => value(change(change([{}, {}], "a", 5), "a", -7)));
  await bbCheck("merge([{ a: 5 }, {}], [{ a: 3, b: 2 }, { a: 1 }])", "[{\"a\":5,\"b\":2},{\"a\":1}]", () => merge([{ a: 5 }, {}], [{ a: 3, b: 2 }, { a: 1 }]));
  await bbCheck("value(merge(merge([{ a: 5 }, {}], [{ b: 2 }, { b: 1 }]), [{ b: 2 }, { b: 1 }]))", "6", () => value(merge(merge([{ a: 5 }, {}], [{ b: 2 }, { b: 1 }]), [{ b: 2 }, { b: 1 }])));
  await bbCheck("((s) => [change(s, \"a\", 1), s][1])([{ a: 1 }, {}])", "[{\"a\":1},{}]", () => ((s) => [change(s, "a", 1), s][1])([{ a: 1 }, {}]));
}
bbMain();
