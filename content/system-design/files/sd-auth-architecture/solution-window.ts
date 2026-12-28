// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: How long does the right survive?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-window.ts (Node.js 22.18 or newer).

type Service = { exp: number; push?: number; cache?: [askedAt: number, seconds: number] };

function windows(services: Record<string, Service>, revokedAt: number): [seconds: number, name: string][] {
  const out = Object.entries(services).map(([name, { exp, push, cache }]): [number, string] => {
    const ends = [exp];
    if (push !== undefined) ends.push(push);
    if (cache) ends.push(cache[0] >= revokedAt ? revokedAt : cache[0] + cache[1]);
    return [Math.max(0, Math.min(...ends) - revokedAt), name];
  });
  return out.sort((a, b) => b[0] - a[0] || (a[1] < b[1] ? -1 : 1));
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
  await bbCheck("windows({ orders: { exp: 600 }, mail: { exp: 600, push: 102 } }, 100)", "[[500,\"orders\"],[2,\"mail\"]]", () => windows({ orders: { exp: 600 }, mail: { exp: 600, push: 102 } }, 100));
  await bbCheck("windows({ a: { exp: 600, cache: [90, 30] }, b: { exp: 110, cache: [90, 30] } }, 100)", "[[20,\"a\"],[10,\"b\"]]", () => windows({ a: { exp: 600, cache: [90, 30] }, b: { exp: 110, cache: [90, 30] } }, 100));
  await bbCheck("windows({ a: { exp: 600, cache: [100, 30] }, b: { exp: 50 } }, 100)", "[[0,\"a\"],[0,\"b\"]]", () => windows({ a: { exp: 600, cache: [100, 30] }, b: { exp: 50 } }, 100));
  await bbCheck("windows({ a: { exp: 600, cache: [20, 30] } }, 100)", "[[0,\"a\"]]", () => windows({ a: { exp: 600, cache: [20, 30] } }, 100));
  await bbCheck("windows({}, 5)", "[]", () => windows({}, 5));
}
bbMain();
