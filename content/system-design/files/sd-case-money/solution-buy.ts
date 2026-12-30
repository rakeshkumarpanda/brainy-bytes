// 8.7 Design payments, a wallet and a stock exchange
// Assignment: Eat through the order book. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-buy.ts (Node.js 22.18 or newer).

type Offer = [price: number, number: number, shares: number];
type Trade = [number: number, shares: number, price: number];

function buy(sells: Offer[], shares: number, limit: number): Trade[] {
  const trades: Trade[] = [];
  // The best price comes first, and at the same price the smaller number.
  for (const [price, number, offered] of sells.toSorted((a, b) => a[0] - b[0] || a[1] - b[1])) {
    if (price > limit || shares === 0) break;
    const n = Math.min(shares, offered);
    trades.push([number, n, price]);
    shares -= n;
  }
  return trades;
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
  await bbCheck("buy([[102, 1, 5], [101, 2, 3], [101, 3, 4]], 5, 101)", "[[2,3,101],[3,2,101]]", () => buy([[102, 1, 5], [101, 2, 3], [101, 3, 4]], 5, 101));
  await bbCheck("buy([[103, 1, 4], [101, 2, 3], [102, 3, 5]], 10, 103)", "[[2,3,101],[3,5,102],[1,2,103]]", () => buy([[103, 1, 4], [101, 2, 3], [102, 3, 5]], 10, 103));
  await bbCheck("buy([[105, 1, 5], [104, 2, 2]], 6, 100)", "[]", () => buy([[105, 1, 5], [104, 2, 2]], 6, 100));
}
bbMain();
