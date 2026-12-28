//@note Math.random cannot start from a seed, so the small generator mulberry32 stands at the top.
//@varies The random numbers are others than those of Python, so the sales and the sums differ from the text. The seed is chosen so that again four sales lie at midnight and the last one left is at minute 14,400.
// The debug round. The report of single days does not fit the report of the month. The program is given, the fault is not.
type Sale = [minute: number, cents: number];

const sum = (numbers: number[]): number => numbers.reduce((a, b) => a + b, 0);

function dayReport(sales: Sale[], day: number): number {
  const start = day * 1440, end = (day + 1) * 1440;
  return sum(sales.filter(([minute]) => start <= minute && minute <= end).map(([, cents]) => cents));
}

const monthReport = (sales: Sale[]): number => sum(sales.map(([, cents]) => cents));
const allDays = (sales: Sale[]): number => sum(Array.from({ length: 30 }, (_, d) => dayReport(sales, d)));

function wrong(sales: Sale[]): boolean {              // the complaint, written as a question with yes or no
  return allDays(sales) !== monthReport(sales);
}

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const random = mulberry32(9);
const below = (end: number): number => Math.floor(random() * end);
// each sale is the minute since the start of the month, and the cents
const sales = Array.from({ length: 4000 }, (): Sale => [below(30 * 1440), 100 + below(8900)]);
console.log("month:", monthReport(sales), " sum of days:", allDays(sales));

let small = sales, looks = 0;                         // cut in half while one half still shows the fault
while (small.length > 1) {
  const half = Math.floor(small.length / 2);
  small = wrong(small.slice(0, half)) ? small.slice(0, half) : small.slice(half);
  looks++;
}
const [[minute, cents]] = small;
const day = Math.floor(minute / 1440);
console.log("after", looks, `cuts one sale is left: (${minute}, ${cents})  minute ${minute} = ${day} x 1440 + ${minute % 1440}`);
console.log(`day ${day - 1} counts ${dayReport(small, day - 1)}  day ${day} counts ${dayReport(small, day)}`);
console.log("sales at midnight in all:", sales.filter(([m]) => m % 1440 === 0).length);
