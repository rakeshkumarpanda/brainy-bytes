//@note A partition is an array that stays sorted. The function place does the halving that bisect does in the Python version. The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers of TypeScript are others than those of Python, so the number of open orders and of orders in March is another one. The read units are the same, because every order has the same size.
type Data = Record<string, string>;
type Item = { sk: string; data: Data };

/** The first place in the sorted items where this sort key could stand. */
function place(items: Item[], sk: string): number {
  let low = 0, high = items.length;
  while (low < high) {
    const middle = (low + high) >>> 1;
    if (items[middle].sk < sk) low = middle + 1;
    else high = middle;
  }
  return low;
}

/** Items live in partitions by pk and are sorted by sk inside a partition. */
class Table {
  readonly parts = new Map<string, Item[]>();

  put(pk: string, sk: string, data: Data): void {
    const items = this.parts.get(pk) ?? [];
    items.splice(place(items, sk), 0, { sk, data });
    this.parts.set(pk, items);
  }

  query(pk: string, { prefix = "", newest = false, limit = Infinity } = {}): Item[] {
    const items = this.parts.get(pk) ?? [];
    const found = items.slice(place(items, prefix), place(items, prefix + "\uffff"));
    if (newest) found.reverse();
    return found.slice(0, limit);
  }
}

function size(items: Item[]): number {
  let bytes = 0;
  for (const { sk, data } of items) {
    bytes += sk.length;
    for (const [name, value] of Object.entries(data)) bytes += name.length + value.length;
  }
  return bytes;
}

function units(items: Item[]): number {  // strongly consistent: 4 KB for each unit, rounded up for the whole answer
  return Math.ceil(size(items) / 4096);
}

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const random = mulberry32(2);
const upTo = (n: number) => Math.floor(random() * n) + 1;
const digits = (n: number, width: number) => String(n).padStart(width, "0");
const shop = new Table();
for (let c = 0; c < 2000; c++) {
  shop.put(`CUSTOMER#${c}`, "PROFILE", { name: `customer ${c}`, city: "Pune" });
  for (let n = 0; n < 30; n++) {
    const day = `2026-${digits(upTo(12), 2)}-${digits(upTo(28), 2)}`;
    shop.put(`CUSTOMER#${c}`, `ORDER#${day}#${digits(n, 4)}`, { status: upTo(4) < 4 ? "paid" : "open", text: "x".repeat(350) });
  }
}

const questions: [string, Item[]][] = [
  ["the profile", shop.query("CUSTOMER#42", { prefix: "PROFILE" })],
  ["the ten newest orders", shop.query("CUSTOMER#42", { prefix: "ORDER#", newest: true, limit: 10 })],
  ["orders of March", shop.query("CUSTOMER#42", { prefix: "ORDER#2026-03" })],
  ["profile and all orders", shop.query("CUSTOMER#42")],
];
for (const [what, items] of questions) {
  const count = String(items.length).padStart(3), bytes = String(size(items)).padStart(6);
  console.log(`${what.padEnd(24)} ${count} items ${bytes} bytes ${units(items)} read units`);
}

// a question that nobody planned for: all open orders of the whole shop
const comma = (n: number) => n.toLocaleString("en-US");
const seen = [...shop.parts.values()].flat();
const open = seen.filter(item => item.data.status === "open");
console.log(`all open orders: ${comma(open.length)} found, ${comma(seen.length)} items read, ${comma(units(seen))} read units`);

// the same question with one more item for each open order, in partitions of its own, one for each month
for (const [pk, part] of [...shop.parts]) {
  for (const { sk, data } of part) {
    if (data.status === "open") shop.put("OPEN#" + sk.slice(6, 13), sk.slice(14) + pk, { customer: pk });
  }
}
const june = shop.query("OPEN#2026-06");
console.log(`open orders of June: ${june.length} items, ${units(june)} read units`);
