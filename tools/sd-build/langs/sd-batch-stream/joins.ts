//@note Two small helpers stand at the top. The function crc32 is the checksum that the other versions take from a library, and mulberry32 is a random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers are others than those of Python, so the loads differ a little and the conclusion is the same.
const MACHINES = 4;

function crc32(text: string): number {
  let sum = -1;
  for (const byte of new TextEncoder().encode(text)) {
    sum ^= byte;
    for (let bit = 0; bit < 8; bit++) sum = (sum >>> 1) ^ (sum & 1 ? 0xedb88320 : 0);
  }
  return ~sum >>> 0;
}

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

type Row = [shop: string, rupees: number];

const random = mulberry32(3);
const shops = new Map(Array.from({ length: 100 }, (_, n) => [`s${n}`, `city ${n % 5}`]));    // a small table, 100 rows
const sales = Array.from({ length: 20_000 }, (): Row => [`s${Math.floor(random() * 100)}`, 10]);   // a large one
const skewed = sales.map((row): Row => (random() < 0.5 ? ["s7", 10] : row));                 // half of all sales in one shop

const homeOf = (key: string): number => crc32(key) % MACHINES;

/** Send both tables over the network, so that equal keys meet on one machine. */
function shuffleJoin(rows: Row[]): [moved: number, load: number[]] {
  const load: number[] = Array(MACHINES).fill(0);
  let moved = 0;
  rows.forEach(([shop], i) => {
    const target = homeOf(shop);
    if (target !== i % MACHINES) moved += 1;               // row i lies on machine i % 4 at the start
    load[target] += 1;
  });
  return [moved, load];
}

/** Leave the large table where it is and copy the small one to every machine. */
function broadcastJoin(rows: Row[]): [moved: number, load: number[]] {
  const load: number[] = Array(MACHINES).fill(rows.length / MACHINES);
  return [shops.size * MACHINES, load];
}

/** Cut the hot key into pieces: s7#0, s7#1 and so on. The other table is copied for each piece. */
function saltedJoin(rows: Row[], hot: string, pieces: number): number[] {
  const load: number[] = Array(MACHINES).fill(0);
  rows.forEach(([shop], i) => {
    const key = shop === hot ? `${shop}#${i % pieces}` : shop;
    load[homeOf(key)] += 1;
  });
  return load;
}

const show = (load: number[]) => `load [${load.join(", ")}], slowest ${Math.max(...load)}`;

for (const [name, rows] of [["even", sales], ["skewed", skewed]] as const) {
  const [moved, uneven] = shuffleJoin(rows);
  console.log(`${name.padEnd(7)} shuffle:   ${String(moved).padStart(6)} rows moved, ${show(uneven)}`);
  const [copied, even] = broadcastJoin(rows);
  console.log(`${name.padEnd(7)} broadcast: ${String(copied).padStart(6)} rows moved, ${show(even)}`);
}
console.log(`skewed  salted:                       ${show(saltedJoin(skewed, "s7", 8))}`);
