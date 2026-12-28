//@note A field with # in front is private for real, and a getter lets everybody read the number. TypeScript does not even compile the line mira.cents = 9999, so the second attempt to cheat goes through Object.assign, which the checker does not see. It ends in a TypeError, because there is a getter and no setter. A wrong amount is a RangeError, which does the job of the ValueError in Python.
//@varies The errors have the names that they have in JavaScript.
// The same card as an object. The number and the rules for it live in one place.
class LunchCard {
  readonly owner: string;
  #cents = 0;

  constructor(owner: string, cents = 0) {
    this.owner = owner;
    if (cents !== 0) this.topUp(cents);
  }

  get cents(): number {
    return this.#cents;
  }

  topUp(cents: number): void {
    if (cents <= 0) throw new RangeError("load an amount above zero");
    this.#cents += cents;
  }

  pay(cents: number): boolean {
    if (cents <= 0) throw new RangeError("pay an amount above zero");
    if (cents > this.#cents) return false;
    this.#cents -= cents;
    return true;
  }
}

const mira = new LunchCard("Mira", 1200), tom = new LunchCard("Tom", 500);
console.log("first lunch: ", mira.pay(650), mira.cents);
console.log("second lunch:", mira.pay(650), mira.cents);
console.log("Tom still has", tom.cents);
for (const wrong of [() => mira.topUp(-900), () => Object.assign(mira, { cents: 9999 })]) {
  try {
    wrong();
  } catch (e) {
    console.log("refused:     ", (e as Error).name);
  }
}
console.log("at the end:  ", mira.cents);
