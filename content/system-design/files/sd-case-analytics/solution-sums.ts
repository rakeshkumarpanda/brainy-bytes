// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Assignment: Sums with late and repeated clicks. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-sums.ts (Node.js 22.18 or newer).

type Click = [id: string, happened: number, arrived: number];
type Counts = Record<number, number>;                // minute -> clicks

function sums(clicks: Click[], wait: number): [live: Counts, late: Counts] {
  const live: Counts = {}, late: Counts = {}, seen = new Set<string>();
  for (const [id, happened, arrived] of clicks) {
    if (seen.has(id)) continue;
    seen.add(id);
    const minute = Math.floor(happened / 60);
    const box = arrived <= (minute + 1) * 60 + wait ? live : late;
    box[minute] = (box[minute] ?? 0) + 1;
  }
  return [live, late];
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
  await bbCheck("sums([[\"a\", 5, 7], [\"b\", 50, 66], [\"b\", 50, 68], [\"c\", 62, 63], [\"d\", 58, 95]], 10)", "[{\"0\":2,\"1\":1},{\"0\":1}]", () => sums([["a", 5, 7], ["b", 50, 66], ["b", 50, 68], ["c", 62, 63], ["d", 58, 95]], 10));
  await bbCheck("sums([[\"a\", 59, 70], [\"b\", 59, 71]], 10)", "[{\"0\":1},{\"0\":1}]", () => sums([["a", 59, 70], ["b", 59, 71]], 10));
  await bbCheck("sums([[\"a\", 1, 200], [\"a\", 1, 201]], 0)", "[{},{\"0\":1}]", () => sums([["a", 1, 200], ["a", 1, 201]], 0));
  await bbCheck("sums([], 10)", "[{},{}]", () => sums([], 10));
}
bbMain();
