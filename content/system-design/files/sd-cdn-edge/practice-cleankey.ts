// 2.3 CDNs and the edge
// Assignment: Build a clean cache key. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-cleankey.ts (Node.js 22.18 or newer).

function cacheKey(path: string, params: [name: string, value: string][], language: string, allowed: string[]): string {
  // your code here
  return "";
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
  await bbCheck("cacheKey(\"/shoes\", [[\"size\", \"42\"], [\"utm\", \"mail\"], [\"color\", \"red\"]], \"de-AT,de\", [\"size\", \"color\"])", "\"/shoes?color=red&size=42|de\"", () => cacheKey("/shoes", [["size", "42"], ["utm", "mail"], ["color", "red"]], "de-AT,de", ["size", "color"]));
  await bbCheck("cacheKey(\"/shoes\", [[\"utm\", \"x\"]], \"EN-us\", [\"size\"])", "\"/shoes|en\"", () => cacheKey("/shoes", [["utm", "x"]], "EN-us", ["size"]));
  await bbCheck("cacheKey(\"/\", [], \"ja\", [])", "\"/|en\"", () => cacheKey("/", [], "ja", []));
}
bbMain();
