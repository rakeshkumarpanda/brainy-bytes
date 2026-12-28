//@note JavaScript has no heap in its standard library. So both sides are arrays that are sorted again after every new order, and the best offer is always the first one. The minus sign for the price of a buyer works in the same way as in the heap.
// A small stock exchange: best price first, and at the same price whoever came first.
type Side = "buy" | "sell";
type Offer = { key: number; number: number; who: string; shares: number };

const buys: Offer[] = [], sells: Offer[] = [];          // two sorted lists, the best offer is always in front
let number = 0;

function order(side: Side, who: string, price: number, shares: number): void {
  number++;                                             // the place in the line
  const [mine, other] = side === "buy" ? [buys, sells] : [sells, buys];
  while (shares > 0 && other.length > 0) {
    const top = other[0], best = Math.abs(top.key);
    if (side === "buy" ? price < best : price > best) break;   // the prices do not meet
    const n = Math.min(shares, top.shares);
    console.log(`   trade: ${n} shares at ${best} between ${who} and ${top.who}`);
    shares -= n;
    top.shares -= n;
    if (top.shares === 0) other.shift();
  }
  if (shares > 0) {
    mine.push({ key: side === "buy" ? -price : price, number, who, shares });
    mine.sort((a, b) => a.key - b.key || a.number - b.number);
  }
}

for (const line of ["sell Asha 101 50", "sell Bela 100 30", "sell Chen 100 40", "buy Dev 99 20", "buy Esha 101 90", "sell Fay 98 30"]) {
  const [side, who, price, shares] = line.split(" ");
  console.log(line);
  order(side as Side, who, Number(price), Number(shares));
}
const show = (offers: Offer[]) => `[${offers.map((o) => `(${o.who}, ${Math.abs(o.key)}, ${o.shares})`).join(", ")}]`;
console.log("left to buy: ", show(buys));
console.log("left to sell:", show(sells));
