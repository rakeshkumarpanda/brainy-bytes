// Program "payment" in JavaScript, from the Brainy Bytes System Design subject.

// JavaScript has no interfaces. The promise is a comment, and any object with a method pay() will do.
// pay(cents) takes the money and returns true, or changes nothing and returns false.
class LunchCard {
  #cents;
  constructor(cents) { this.#cents = cents; }
  pay(cents) {
    if (cents > this.#cents) return false;
    this.#cents -= cents;
    return true;
  }
}

class Voucher {
  #used = false;
  pay(cents) {
    if (this.#used || cents > 700) return false;
    this.#used = true;
    return true;
  }
}

function buy(name, cents, ways) {
  for (const way of ways)
    if (way.pay(cents)) return `${name}: paid with ${way.constructor.name}`;
  return `${name}: please pay in cash`;
}

const ways = [new Voucher(), new LunchCard(1000)];
console.log(buy('soup', 450, ways));
console.log(buy('fish', 650, ways));
console.log(buy('rice', 500, ways));
