//@note Math.random cannot start from a seed, so a small generator called mulberry32 makes the random numbers. The same seed gives the same table in every run.
//@varies The random numbers are others than those of Python, so two numbers of the middle column differ a little and the conclusion is the same.
// 100 edge cities, one origin. A page lives 60 seconds at the edge. How often is the origin asked?
const CITIES = 100, LIFE = 60, HOUR = 3600;
let state = 8;                                       // the seed

function random(): number {                          // mulberry32: a number from 0 up to 1
  state = (state + 0x6d2b79f5) | 0;
  let t = Math.imul(state ^ (state >>> 15), 1 | state);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
}

function oneHour(readersPerSecond: number, shield: boolean): { hitRate: number; origin: number } {
  //@ For each city the second at which it got its copy.
  const edge: number[] = new Array(CITIES).fill(-LIFE);
  let middle = -LIFE;                                // when the shield got its copy
  let origin = 0, edgeHits = 0, reads = 0;
  for (let second = 0; second < HOUR; second++) {
    for (let reader = 0; reader < readersPerSecond; reader++) {
      reads += 1;
      const city = Math.floor(random() * CITIES);
      //@ A fresh copy in this city.
      if (second - edge[city] < LIFE) {
        edgeHits += 1;
        continue;
      }
      if (shield && second - middle < LIFE) {
        //@ The shield has a fresh copy and fills the city.
        edge[city] = second;                         // the origin sleeps
        continue;
      }
      //@ Only here the origin has to work.
      origin += 1;
      middle = edge[city] = second;
    }
  }
  return { hitRate: edgeHits / reads, origin };
}

const cell = (value: string | number, width: number) => value.toLocaleString("en-US").padStart(width);

console.log("readers/s   edge hit rate   origin without shield   origin with shield");
for (const rate of [1, 10, 100]) {
  const alone = oneHour(rate, false);
  const behind = oneHour(rate, true);
  const percent = (alone.hitRate * 100).toFixed(0) + "%";
  console.log(`${cell(rate, 9)}   ${cell(percent, 12)}   ${cell(alone.origin, 21)}   ${cell(behind.origin, 18)}`);
}
