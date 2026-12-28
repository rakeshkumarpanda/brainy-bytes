// 2.2 Caching patterns and failures
// Assignment: Replay a day through LRU. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-lruhits.js (Node.js 22 or newer).

function lruHits(reads, size) {
  // your code here
  return -1;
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
  await bbCheck("lruHits([...\"ABCADEA\"], 3)", "2", () => lruHits([..."ABCADEA"], 3));
  await bbCheck("lruHits([...\"AABABCDABEFAB\"], 3)", "3", () => lruHits([..."AABABCDABEFAB"], 3));
  await bbCheck("lruHits([...\"ABAB\"], 1)", "0", () => lruHits([..."ABAB"], 1));
  await bbCheck("lruHits([...\"AAAA\"], 0)", "0", () => lruHits([..."AAAA"], 0));
}
bbMain();
