//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed. The key of the index is one text such as "red 2020", because a Map does not find an array again by its content. The seed was chosen so that there are as many red cars of 2020 as in the lesson text.
// 100,000 cars on 10 machines, divided by the number of the car. The question: all red cars of the year 2020.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

type Index = Map<string, number[]>;  // term -> the numbers of the cars

const random = mulberry32(147);
const MACHINES = 10;
const COLOURS = ["red", "blue", "white", "black", "green"];
const pick = (n: number) => Math.floor(random() * n);
const cars = Array.from({ length: 100_000 }, () => ({ colour: COLOURS[pick(5)], year: 2001 + pick(25) }));

function add(index: Index, term: string, n: number): void {
  if (!index.has(term)) index.set(term, []);
  index.get(term)!.push(n);
}

const local: Index[] = Array.from({ length: MACHINES }, () => new Map());   // each machine indexes only its own cars
const forAll: Index[] = Array.from({ length: MACHINES }, () => new Map());  // one index for all, divided by its own key
const home = (term: string) => [...term].reduce((sum, letter) => sum + letter.charCodeAt(0), 0) % MACHINES;
cars.forEach(({ colour, year }, n) => {
  add(local[n % MACHINES], `${colour} ${year}`, n);
  add(forAll[home(`${colour} ${year}`)], `${colour} ${year}`, n);
});

const want = "red 2020";
const a = local.flatMap(index => index.get(want) ?? []).sort((x, y) => x - y);
const b = forAll[home(want)].get(want) ?? [];
console.log("same answer:", a.length === b.length && a.every((n, i) => n === b[i]), a.length, "cars");
console.log("asked with a local index:", MACHINES, "machines, with a global one: 1 for the list, then",
  new Set(b.map(n => n % MACHINES)).size, "for the cars");

console.log("chance that at least one machine is slow, if each is slow in 1 of 100 cases");
for (const asked of [1, 10, 100]) {
  console.log(`  ${String(asked).padStart(3)} machines: ${(100 * (1 - 0.99 ** asked)).toFixed(0)}%`);
}

const n = 4711, { colour, year } = cars[n];  // one car is painted, from its colour to another one
const other = colour !== "blue" ? "blue" : "red";
const machinesLocal = new Set([n % MACHINES]);
const machinesGlobal = new Set([n % MACHINES, home(`${colour} ${year}`), home(`${other} ${year}`)]);
console.log("painting one car writes on", machinesLocal.size, "machine with a local index and on", machinesGlobal.size, "with a global one");
