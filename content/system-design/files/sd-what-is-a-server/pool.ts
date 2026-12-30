// 1.1 What happens when you open a link
// Program "pool" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node pool.ts (Node.js 22.18 or newer).

// A web server with a fixed pool of workers. Each request needs one worker for some milliseconds.
// Requests that find every worker busy wait in the backlog.
const workers = 2;
const arrivals = [0, 0, 10, 20, 20, 30];       // ms when each request arrives
const service = 50;                            // ms each request holds a worker

const freeAt: number[] = Array(workers).fill(0);         // when each worker is next free
const pad = (ms: number) => String(ms).padStart(3);

arrivals.forEach((t, i) => {
  const w = freeAt.indexOf(Math.min(...freeAt));         // the worker who is free first
  const start = Math.max(t, freeAt[w]);
  freeAt[w] = start + service;
  const wait = start - t;
  console.log(`request ${i + 1}: arrives ${pad(t)} ms, worker ${w + 1}, waits ${pad(wait)} ms, done at ${pad(freeAt[w])} ms`);
});
console.log("last answer at", Math.max(...freeAt), "ms");
