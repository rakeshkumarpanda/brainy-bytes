// 2.4 Object and blob storage
// Program "coding" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node coding.ts (Node.js 22.18 or newer).

// Erasure coding with numbers you can follow: 4 pieces of data, 2 extra pieces, and any 4 of the 6 are enough.
const P = 257;                                          // all sums are taken modulo this prime
const K = 4, N = 6;

type Point = [x: number, y: number];
type Piece = number | null;                             // null is a lost piece

const mod = (n: number): number => ((n % P) + P) % P;

function inverse(n: number): number {
  let result = 1;
  for (let i = 0; i < P - 2; i++) result = mod(result * n);
  return result;
}

// The one curve of degree K-1 through K points, read off at position x (Lagrange).
function at(points: Point[], x: number): number {
  let total = 0;
  for (const [xi, yi] of points) {
    let top = 1, bottom = 1;
    for (const [xj] of points) {
      if (xj !== xi) {
        top = mod(top * (x - xj));
        bottom = mod(bottom * (xi - xj));
      }
    }
    total += yi * top * inverse(bottom);
  }
  return mod(total);
}

function encode(data: number[]): number[] {
  const points = data.map((y, x): Point => [x, y]);     // positions 0 to 3 carry the data itself
  return [...data, ...Array.from({ length: N - K }, (_, i) => at(points, K + i))];
}

function repair(pieces: Piece[]): number[] | null {
  const alive = pieces.flatMap((y, x): Point[] => (y === null ? [] : [[x, y]])).slice(0, K);
  if (alive.length < K) return null;
  return pieces.map((_, x) => at(alive, x));
}

const lose = (row: number[], lost: number[]): Piece[] => row.map((y, x) => (lost.includes(x) ? null : y));
const same = (a: number[] | null, b: number[]): boolean => a !== null && a.every((y, x) => y === b[x]);
const show = (pieces: Piece[] | null): string => JSON.stringify(pieces);

// All ways to pick count of the numbers from first to N - 1.
function combinations(count: number, first = 0): number[][] {
  if (count === 0) return [[]];
  const ways: number[][] = [];
  for (let x = first; x < N; x++) {
    for (const rest of combinations(count - 1, x + 1)) ways.push([x, ...rest]);
  }
  return ways;
}

const text = [...new TextEncoder().encode("photo-01")];
const rows: number[][] = [];
for (let i = 0; i < text.length; i += K) rows.push(encode(text.slice(i, i + K)));
for (const r of rows) console.log("data", show(r.slice(0, K)), " extra", show(r.slice(K)));
const broken = lose(rows[0], [1, 4]);
console.log("machines 1 and 4 are gone:", show(broken));
console.log("repaired:                 ", show(repair(broken)));
for (const lost of [1, 2, 3]) {
  const ways = combinations(lost);
  const good = ways.filter((w) => rows.every((r) => same(repair(lose(r, w)), r))).length;
  console.log(`${lost} machines lost: ${good} of ${ways.length} cases repaired`);
}
console.log(`space: ${N / K} times the data, three copies need 3.0 times`);
