//== starter
type Offer = [price: number, number: number, shares: number];
type Trade = [number: number, shares: number, price: number];

function buy(sells: Offer[], shares: number, limit: number): Trade[] {
  // your code here
  return [];
}
//== solution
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
//== tests
buy([[102, 1, 5], [101, 2, 3], [101, 3, 4]], 5, 101)
buy([[103, 1, 4], [101, 2, 3], [102, 3, 5]], 10, 103)
buy([[105, 1, 5], [104, 2, 2]], 6, 100)
