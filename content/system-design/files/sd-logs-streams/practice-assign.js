// 5.1 Logs, Kafka and brokers
// Assignment: Deal out the partitions, and move as few as possible. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-assign.js (Node.js 22 or newer).

function rebalance(old, members, partitions) {
  // your code here
  return Object.fromEntries(members.map(m => [m, []]));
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
  await bbCheck("rebalance({}, [\"a\"], 4)", "{\"a\":[0,1,2,3]}", () => rebalance({}, ["a"], 4));
  await bbCheck("rebalance({ a: [0, 1, 2, 3] }, [\"a\", \"b\"], 4)", "{\"a\":[0,1],\"b\":[2,3]}", () => rebalance({ a: [0, 1, 2, 3] }, ["a", "b"], 4));
  await bbCheck("rebalance({ a: [0, 1], b: [2, 3] }, [\"b\"], 4)", "{\"b\":[0,1,2,3]}", () => rebalance({ a: [0, 1], b: [2, 3] }, ["b"], 4));
  await bbCheck("rebalance({ a: [0, 1], b: [2, 3] }, [\"a\", \"b\", \"c\"], 4)", "{\"a\":[0,1],\"b\":[2],\"c\":[3]}", () => rebalance({ a: [0, 1], b: [2, 3] }, ["a", "b", "c"], 4));
  await bbCheck("rebalance({ a: [0], b: [1] }, [\"a\", \"b\", \"c\"], 2)", "{\"a\":[0],\"b\":[1],\"c\":[]}", () => rebalance({ a: [0], b: [1] }, ["a", "b", "c"], 2));
  await bbCheck("rebalance({ a: [0, 3], b: [1, 4], c: [2, 5] }, [\"a\", \"c\"], 6)", "{\"a\":[0,1,3],\"c\":[2,4,5]}", () => rebalance({ a: [0, 3], b: [1, 4], c: [2, 5] }, ["a", "c"], 6));
}
bbMain();
