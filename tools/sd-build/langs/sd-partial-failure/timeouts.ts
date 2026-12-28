//@note JavaScript has only equally spread random numbers and no seed. The function mulberry32 is a small generator with a seed, and bell makes a number on a bell curve out of two of its numbers.
//@varies The random numbers are others than those of Python, so the counts differ a little and the conclusions are the same.
// Which timeout is right? 10,000 answers of a healthy server, most of them quick, a few slow.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const random = mulberry32(4);
const bell = () => Math.sqrt(-2 * Math.log(1 - random())) * Math.cos(2 * Math.PI * random());

const answers: number[] = [];
for (let i = 0; i < 10_000; i++) {
  let ms = Math.exp(3 + 0.4 * bell());                 // around 20 ms
  if (random() < 0.01) ms += 100 + 800 * random();     // one in a hundred meets a queue or a pause
  answers.push(ms);
}
answers.sort((a, b) => a - b);

const percentile = (p: number) => Math.round(answers[Math.floor(answers.length * p / 100) - 1]);

console.log(`half are done in ${percentile(50)} ms, 99 percent in ${percentile(99)} ms, 99.9 percent in ${percentile(99.9)} ms`);
console.log("timeout   healthy answers given up   wait for a dead server, 3 attempts");
for (const timeout of [30, 60, 100, 300, 1000, 5000]) {
  const givenUp = answers.filter(a => a > timeout).length;
  const share = (100 * givenUp / answers.length).toFixed(2).padStart(5);
  const wait = (3 * timeout / 1000).toFixed(2).padStart(7);
  console.log(`${String(timeout).padStart(5)} ms   ${String(givenUp).padStart(6)} = ${share}%            ${wait} s`);
}
