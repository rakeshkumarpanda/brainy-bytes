// 2.3 CDNs and the edge
// Assignment: Build a clean cache key. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-cleankey.js (Node.js 22 or newer).

function cacheKey(path, params, language, allowed) {
  const kept = params.filter(([name]) => allowed.includes(name)).map(([name, value]) => `${name}=${value}`).sort();
  const query = kept.length > 0 ? "?" + kept.join("&") : "";
  const two = language.slice(0, 2).toLowerCase();
  const lang = ["de", "fr", "en"].includes(two) ? two : "en";
  return `${path}${query}|${lang}`;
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
  await bbCheck("cacheKey(\"/shoes\", [[\"size\", \"42\"], [\"utm\", \"mail\"], [\"color\", \"red\"]], \"de-AT,de\", [\"size\", \"color\"])", "\"/shoes?color=red&size=42|de\"", () => cacheKey("/shoes", [["size", "42"], ["utm", "mail"], ["color", "red"]], "de-AT,de", ["size", "color"]));
  await bbCheck("cacheKey(\"/shoes\", [[\"utm\", \"x\"]], \"EN-us\", [\"size\"])", "\"/shoes|en\"", () => cacheKey("/shoes", [["utm", "x"]], "EN-us", ["size"]));
  await bbCheck("cacheKey(\"/\", [], \"ja\", [])", "\"/|en\"", () => cacheKey("/", [], "ja", []));
}
bbMain();
