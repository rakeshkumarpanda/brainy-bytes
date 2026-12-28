// 8.14 The low level design round
// Program "dead" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node dead.ts (Node.js 22.18 or newer).

// Two employees move money between two boxes in opposite directions. Each needs both boxes at the same time.
import { setTimeout as sleep } from "node:timers/promises";

class Lock {
  #taken = false;
  #line: (() => void)[] = [];

  /** Waits for the lock. With a time limit the answer can be false. */
  acquire(timeout?: number): Promise<boolean> {
    if (!this.#taken) {
      this.#taken = true;
      return Promise.resolve(true);
    }
    return new Promise((answer) => {
      const myTurn = () => answer(true);
      this.#line.push(myTurn);
      if (timeout === undefined) return;
      setTimeout(() => {
        this.#line = this.#line.filter((other) => other !== myTurn);
        answer(false);                                       // does nothing if my turn has come before
      }, timeout);
    });
  }

  release(): void {
    const next = this.#line.shift();
    if (next) next();                                        // the lock goes to the first one in the line
    else this.#taken = false;
  }
}

type Box = { name: string; cents: number; lock: Lock };

async function move(a: Box, b: Box, cents: number, inOrder: boolean): Promise<string> {
  const [first, second] = inOrder && b.name < a.name ? [b, a] : [a, b];
  await first.lock.acquire();
  try {
    await sleep(50);                                         // enough time for the other one to take his first box
    if (!(await second.lock.acquire(500))) return "gave up";
    a.cents -= cents;
    b.cents += cents;
    second.lock.release();
    return "done";
  } finally {
    first.lock.release();
  }
}

for (const inOrder of [false, true]) {
  const north: Box = { name: "north", cents: 1000, lock: new Lock() };
  const south: Box = { name: "south", cents: 1000, lock: new Lock() };
  const answers = await Promise.all([move(north, south, 300, inOrder), move(south, north, 100, inOrder)]);
  console.log(inOrder ? "always north first:" : "each his own order: ",
    answers.includes("gave up") ? "at least one gave up" : "both done",
    inOrder ? `north ${north.cents} south ${south.cents}` : "");
}
