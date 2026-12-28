// 6.7 Resilience: when the neighbours are in trouble
// Program "breaker" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node breaker.ts (Node.js 22.18 or newer).

// A circuit breaker. The clock is handed over, so that we can move it by hand.
class Refused extends Error {}

class Breaker {
  state: "closed" | "open" | "half open" = "closed";
  #failures = 0;
  #opened = 0;
  #clock: () => number;
  #limit: number;
  #rest: number;

  constructor(clock: () => number, { limit = 3, rest = 10 } = {}) {
    this.#clock = clock;
    this.#limit = limit;
    this.#rest = rest;
  }

  call<T>(work: () => T): T {
    if (this.state === "open") {
      if (this.#clock() < this.#opened + this.#rest) throw new Refused("not even tried");
      this.state = "half open";
    }
    let result: T;
    try {
      result = work();
    } catch (error) {
      this.#failures++;
      if (this.state === "half open" || this.#failures >= this.#limit) {
        this.state = "open";
        this.#opened = this.#clock();
      }
      throw error;
    }
    this.state = "closed";
    this.#failures = 0;
    return result;
  }
}

let time = 0;
const healthyFrom = 20;

function reviews(): string {
  if (time < healthyFrom) throw new Error("no answer after 1 s");
  return "5 stars";
}

const breaker = new Breaker(() => time);
let waited = 0;
for (time of [0, 2, 4, 6, 8, 13, 15, 16, 22, 24, 26]) {
  let answer: string;
  try {
    answer = breaker.call(reviews);
  } catch (error) {
    if (!(error instanceof Refused)) waited++;
    answer = `page without stars (${(error as Error).message})`;
  }
  console.log(`second ${String(time).padStart(2)}  ${breaker.state.padEnd(9)} ${answer}`);
}
console.log("customers who waited for nothing:", waited);
