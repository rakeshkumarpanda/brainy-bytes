// 2.5 Queues and async work
// Program "burst" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node burst.ts (Node.js 22.18 or newer).

// A sale begins. Jobs arrive faster than the workers can do them, and later slower.
const arrivals = [40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40];     // jobs per minute, one number per minute
const workers = 5;
const perWorker = 20;                                                     // jobs one worker finishes in a minute
const capacity = workers * perWorker;

const cell = (value: number | string, width: number) => String(value).padStart(width);

let waiting = 0;
console.log("minute  arrive  done  waiting  a new job waits");
for (const [i, arrive] of arrivals.entries()) {
  waiting += arrive;
  const done = Math.min(waiting, capacity);
  waiting -= done;
  const wait = (waiting / capacity).toFixed(1);
  console.log(`${cell(i + 1, 6)}  ${cell(arrive, 6)}  ${cell(done, 4)}  ${cell(waiting, 7)}  ${cell(wait, 9)} min`);
}
