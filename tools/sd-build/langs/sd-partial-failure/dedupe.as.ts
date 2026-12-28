//== starter
type Call = [key: string, amount: number, now: number];

class Bank {
  balance: number;
  readonly keep: number;

  constructor(balance: number, keep: number) {
    this.balance = balance;
    this.keep = keep;
  }

  /** Returns the new balance, or "key reused" or "refused". */
  pay(key: string, amount: number, now: number): number | string {
    // your code here
    return this.balance;
  }
}

function play(balance: number, keep: number, calls: Call[]): (number | string)[] {
  const bank = new Bank(balance, keep);
  return calls.map(call => bank.pay(...call));
}
//== solution
type Call = [key: string, amount: number, now: number];

class Bank {
  balance: number;
  readonly keep: number;
  private done = new Map<string, { at: number; amount: number; answer: number }>();

  constructor(balance: number, keep: number) {
    this.balance = balance;
    this.keep = keep;
  }

  /** Returns the new balance, or "key reused" or "refused". */
  pay(key: string, amount: number, now: number): number | string {
    const old = this.done.get(key);
    if (old && now - old.at <= this.keep) return amount === old.amount ? old.answer : "key reused";
    if (amount > this.balance) return "refused";
    this.balance -= amount;
    this.done.set(key, { at: now, amount, answer: this.balance });
    return this.balance;
  }
}

function play(balance: number, keep: number, calls: Call[]): (number | string)[] {
  const bank = new Bank(balance, keep);
  return calls.map(call => bank.pay(...call));
}
//== tests
play(1000, 60, [["a", 100, 0], ["a", 100, 5], ["b", 100, 6]])
play(1000, 60, [["a", 100, 0], ["b", 50, 1], ["a", 100, 2]])
play(1000, 60, [["a", 100, 0], ["a", 200, 5]])
play(50, 60, [["a", 100, 0], ["a", 40, 1], ["a", 40, 2]])
play(1000, 60, [["a", 100, 0], ["a", 100, 60], ["a", 100, 61]])
