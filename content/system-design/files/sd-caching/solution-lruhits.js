// 2.2 Caching patterns and failures
// Assignment: Replay a day through LRU. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-lruhits.js (Node.js 22 or newer).

function lruHits(reads, size) {
  if (size === 0) return 0;
  const cache = new Set();                   // a Set keeps the order in which keys were added
  let hits = 0;
  for (const key of reads) {
    if (cache.delete(key)) hits++;           // it was there: a hit, and it leaves its old place
    else if (cache.size === size) cache.delete(cache.values().next().value);
    cache.add(key);                          // now it is at the back
  }
  return hits;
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
