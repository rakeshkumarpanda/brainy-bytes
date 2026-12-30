//== starter
class Bank {
  constructor(balance, keep) {
    this.balance = balance;
    this.keep = keep;
  }

  /** Returns the new balance, or "key reused" or "refused". */
  pay(key, amount, now) {
    // your code here
    return this.balance;
  }
}

function play(balance, keep, calls) {
  const bank = new Bank(balance, keep);
  return calls.map(call => bank.pay(...call));
}
//== solution
class Bank {
  done = new Map();

  constructor(balance, keep) {
    this.balance = balance;
    this.keep = keep;
  }

  /** Returns the new balance, or "key reused" or "refused". */
  pay(key, amount, now) {
    const old = this.done.get(key);
    if (old && now - old.at <= this.keep) return amount === old.amount ? old.answer : "key reused";
    if (amount > this.balance) return "refused";
    this.balance -= amount;
    this.done.set(key, { at: now, amount, answer: this.balance });
    return this.balance;
  }
}

function play(balance, keep, calls) {
  const bank = new Bank(balance, keep);
  return calls.map(call => bank.pay(...call));
}
//== tests
play(1000, 60, [["a", 100, 0], ["a", 100, 5], ["b", 100, 6]])
play(1000, 60, [["a", 100, 0], ["b", 50, 1], ["a", 100, 2]])
play(1000, 60, [["a", 100, 0], ["a", 200, 5]])
play(50, 60, [["a", 100, 0], ["a", 40, 1], ["a", 40, 2]])
play(1000, 60, [["a", 100, 0], ["a", 100, 60], ["a", 100, 61]])
