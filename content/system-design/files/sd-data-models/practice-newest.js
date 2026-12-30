// 3.2 Choosing a data model
// Assignment: The newest messages across buckets. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-newest.js (Node.js 22 or newer).

// The key of a partition is a text of the channel and the bucket, for example "a 2".
function newest(partitions, channel, bucket, n) {
  // your code here
  return [[], 0];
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
  await bbCheck("newest(new Map([[\"a 2\", [21, 22]], [\"a 1\", [11, 12, 13]]]), \"a\", 2, 3)", "[[22,21,13],2]", () => newest(new Map([["a 2", [21, 22]], ["a 1", [11, 12, 13]]]), "a", 2, 3));
  await bbCheck("newest(new Map([[\"a 2\", [21, 22, 23]]]), \"a\", 2, 2)", "[[23,22],1]", () => newest(new Map([["a 2", [21, 22, 23]]]), "a", 2, 2));
  await bbCheck("newest(new Map([[\"a 0\", [1]]]), \"a\", 3, 5)", "[[1],4]", () => newest(new Map([["a 0", [1]]]), "a", 3, 5));
  await bbCheck("newest(new Map([[\"b 1\", [5]]]), \"a\", 1, 1)", "[[],2]", () => newest(new Map([["b 1", [5]]]), "a", 1, 1));
}
bbMain();
