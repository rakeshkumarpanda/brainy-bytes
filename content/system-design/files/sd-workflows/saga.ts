// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "saga" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node saga.ts (Node.js 22.18 or newer).

class Failed extends Error {}
class NoAnswer extends Error {}

type Step = { name: string; run: () => void; undo: () => void };

/** Three companies. Each one has its own records, and there is no transaction across them. */
class Trip {
  readonly booked: Record<string, string> = {};
  readonly noCar: boolean;
  hotelLineBad: number;

  constructor({ noCar = false, hotelLineBad = 0 } = {}) {
    this.noCar = noCar;
    this.hotelLineBad = hotelLineBad;
  }

  book(what: string): void {
    if (what === "car" && this.noCar) throw new Failed("no car left");
    this.booked[what] = "booked";
  }

  cancel(what: string): void {
    if (what === "hotel" && this.hotelLineBad > 0) {
      this.hotelLineBad -= 1;
      throw new NoAnswer("no answer from the hotel");
    }
    this.booked[what] = "cancelled";               // doing it twice gives the same result
  }
}

/** Repeats an undo until it works, because it may never be given up. Returns the number of tries. */
function insist(undo: () => void): number {
  for (let tries = 1; ; tries++) {
    try {
      undo();
      return tries;
    } catch (error) {
      if (!(error instanceof NoAnswer)) throw error;
    }
  }
}

/** Go forward, and on a failure undo what was done, last one first. */
function saga(steps: Step[]): string {
  const done: Step[] = [];
  for (const step of steps) {
    try {
      step.run();
      console.log("  done    ", step.name);
      done.push(step);
    } catch (error) {
      if (!(error instanceof Failed)) throw error;
      console.log("  failed  ", step.name, "because", error.message);
      for (const old of done.reverse()) console.log("  undone  ", old.name, `at try ${insist(old.undo)}`);
      return "nothing booked";
    }
  }
  return "trip booked";
}

for (const trip of [new Trip(), new Trip({ noCar: true, hotelLineBad: 2 })]) {
  const steps = ["flight", "hotel", "car"].map(name => ({ name, run: () => trip.book(name), undo: () => trip.cancel(name) }));
  console.log(saga(steps));
  console.log("  records:", trip.booked);
}
