// Program "payment" in TypeScript, from the Brainy Bytes System Design subject.

/** The promise: take the money and return true, or change nothing and return false. */
interface Payment {
  pay(cents: number): boolean;
}

class LunchCard implements Payment {
  private cents: number;
  constructor(cents: number) { this.cents = cents; }
  pay(cents: number): boolean {
    if (cents > this.cents) return false;
    this.cents -= cents;
    return true;
  }
}

class Voucher implements Payment {
  private used = false;
  pay(cents: number): boolean {
    if (this.used || cents > 700) return false;
    this.used = true;
    return true;
  }
}

function buy(name: string, cents: number, ways: Payment[]): string {
  for (const way of ways)
    if (way.pay(cents)) return `${name}: paid with ${way.constructor.name}`;
  return `${name}: please pay in cash`;
}

const ways: Payment[] = [new Voucher(), new LunchCard(1000)];
console.log(buy('soup', 450, ways));
console.log(buy('fish', 650, ways));
console.log(buy('rice', 500, ways));
