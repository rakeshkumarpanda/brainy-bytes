//== starter
class LimitCard {
  constructor(cents, limit) {
    // your code here
  }

  topUp(amount) { return false; }

  pay(amount) { return false; }

  newDay() {}

  balance() { return -1; }
}

function play(card, steps) {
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
  #cents;
  #limit;
  #today = 0;

  constructor(cents, limit) {
    this.#cents = cents;
    this.#limit = limit;
  }

  topUp(amount) {
    if (amount <= 0) return false;
    this.#cents += amount;
    return true;
  }

  pay(amount) {
    if (amount <= 0 || amount > this.#cents || this.#today + amount > this.#limit) return false;
    this.#cents -= amount;
    this.#today += amount;
    return true;
  }

  newDay() { this.#today = 0; }

  balance() { return this.#cents; }
}

function play(card, steps) {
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
