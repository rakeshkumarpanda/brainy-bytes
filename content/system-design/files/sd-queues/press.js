// 2.5 Queues and async work
// Program "press" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node press.js (Node.js 22 or newer).

// Too much work, for ever. A queue without a limit against a queue with one.

function run(limit, seconds = 60, arrive = 12, capacity = 10, patience = 5) {
  const queue = [];
  let good = 0, late = 0, refused = 0;
  for (let now = 0; now < seconds; now++) {
    for (let i = 0; i < arrive; i++) {
      if (limit > 0 && queue.length >= limit) {
        refused += 1;                             // an honest and immediate no
      } else {
        queue.push(now);                          // remember when it came
      }
    }
    for (const came of queue.splice(0, capacity)) {      // splice takes the first ones out of the queue
      if (now - came <= patience) good += 1;
      else late += 1;                             // work for somebody who has left
    }
  }
  return { good, late, refused, waiting: queue.length };
}

const cell = (value, width) => String(value).padStart(width);

console.log("limit    in time   too late   refused   still waiting");
for (const limit of [0, 200, 50, 10]) {
  const r = run(limit);
  console.log(`${cell(limit || "none", 5)}  ${cell(r.good, 8)} ${cell(r.late, 10)} ${cell(r.refused, 9)} ${cell(r.waiting, 15)}`);
}
