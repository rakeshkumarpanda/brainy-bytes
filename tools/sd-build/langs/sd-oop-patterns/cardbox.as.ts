//== starter
class LimitCard {
  constructor(cents: number, limit: number) {
    // your code here
  }

  topUp(amount: number): boolean { return false; }

  pay(amount: number): boolean { return false; }

  newDay(): void {}

  balance(): number { return -1; }
}

type Step = ["topUp" | "pay", number] | ["newDay" | "balance"];

function play(card: LimitCard, steps: Step[]): (boolean | number | null)[] {
  return steps.map((step) => {
    switch (step[0]) {
      case "topUp": return card.topUp(step[1]);
      case "pay": return card.pay(step[1]);
      case "balance": return card.balance();
      default: card.newDay(); return null;
    }
  });
}
//== solution
class LimitCard {
  #cents: number;
  #limit: number;
  #today = 0;

  constructor(cents: number, limit: number) {
    this.#cents = cents;
    this.#limit = limit;
  }

  topUp(amount: number): boolean {
    if (amount <= 0) return false;
    this.#cents += amount;
    return true;
  }

  pay(amount: number): boolean {
    if (amount <= 0 || amount > this.#cents || this.#today + amount > this.#limit) return false;
    this.#cents -= amount;
    this.#today += amount;
    return true;
  }

  newDay(): void { this.#today = 0; }

  balance(): number { return this.#cents; }
}

type Step = ["topUp" | "pay", number] | ["newDay" | "balance"];

function play(card: LimitCard, steps: Step[]): (boolean | number | null)[] {
  return steps.map((step) => {
    switch (step[0]) {
      case "topUp": return card.topUp(step[1]);
      case "pay": return card.pay(step[1]);
      case "balance": return card.balance();
      default: card.newDay(); return null;
    }
  });
}
//== tests
play(new LimitCard(2000, 800), [["pay", 650], ["pay", 250], ["pay", 150], ["balance"]])
play(new LimitCard(2000, 800), [["pay", 800], ["pay", 1], ["newDay"], ["pay", 800], ["balance"]])
play(new LimitCard(100, 800), [["pay", 200], ["pay", -5], ["topUp", -5], ["topUp", 200], ["pay", 300], ["balance"]])
