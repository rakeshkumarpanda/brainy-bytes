// 8.13 Object oriented design and patterns
// Program "lsp" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node lsp.js (Node.js 22 or newer).

// One test for the promise of a card, run against every kind of card.
class Card {
  constructor(cents) { this.cents = cents; }

  /** Returns true and takes the money, or returns false and changes nothing. */
  pay(cents) {
    if (cents > this.cents) return false;
    this.cents -= cents;
    return true;
  }
}

class BonusCard extends Card {                       // keeps the promise and adds something
  points = 0;
  pay(cents) {
    const ok = super.pay(cents);
    if (ok) this.points += Math.floor(cents / 100);
    return ok;
  }
}

class WeekdayCard extends Card {                     // asks for more than the promise says
  pay(cents) {
    if (cents > 500) throw new Error("only small amounts");
    return super.pay(cents);
  }
}

class CreditCard extends Card {                      // gives less than the promise says
  pay(cents) {
    this.cents -= cents;
    return this.cents >= 0;
  }
}

function check(Kind) {
  const card = new Kind(1000);
  if (card.pay(650) !== true || card.cents !== 350) return "took the wrong amount";
  if (card.pay(650) !== false) return "said yes without money";
  if (card.cents !== 350) return "said no and took the money";
  return "keeps the promise";
}

for (const Kind of [Card, BonusCard, WeekdayCard, CreditCard]) {
  let result;
  try {
    result = check(Kind);
  } catch (e) {
    result = `stops the caller: ${e.message}`;
  }
  console.log(Kind.name.padEnd(12) + result);
}
