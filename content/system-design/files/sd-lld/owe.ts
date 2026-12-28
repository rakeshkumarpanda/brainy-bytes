// Program "owe" in TypeScript, from the Brainy Bytes System Design subject.

type Shares = Record<string, number>;
interface Payment { from: string; to: string; cents: number }

/** Share the last cents out one by one, so that the shares always add up. */
function equal(cents: number, people: string[]): Shares {
  const share = Math.floor(cents / people.length), rest = cents % people.length;
  return Object.fromEntries(people.map((p, i) => [p, share + (i < rest ? 1 : 0)]));
}

class Group {
  private balance = new Map<string, number>();       // above zero: gets money. The sum is always 0

  constructor(people: string[]) { for (const p of people) this.balance.set(p, 0); }

  spend(payer: string, cents: number, shares: Shares): boolean {
    const sum = Object.values(shares).reduce((a, b) => a + b, 0);
    if (cents <= 0 || sum !== cents || ![payer, ...Object.keys(shares)].every(p => this.balance.has(p))) return false;
    this.add(payer, cents);
    for (const [person, share] of Object.entries(shares)) this.add(person, -share);
    return true;
  }

  private add(person: string, cents: number): void { this.balance.set(person, this.balance.get(person)! + cents); }

  balances(): [string, number][] { return [...this.balance]; }

  settle(): Payment[] {
    const left = new Map(this.balance), plan: Payment[] = [];
    for (;;) {
      const order = [...left].sort((a, b) => a[1] - b[1] || (a[0] < b[0] ? -1 : 1));
      const [poor, low] = order[0], high = order[order.length - 1][1];
      const rich = order.find(x => x[1] === high)![0], cents = Math.min(-low, high);
      if (cents === 0) return plan;
      left.set(poor, low + cents);
      left.set(rich, high - cents);
      plan.push({ from: poor, to: rich, cents });
    }
  }
}

const everybody = ['Ana', 'Ben', 'Cem', 'Dia'];
const trip = new Group(everybody);
trip.spend('Ana', 10000, equal(10000, ['Ana', 'Ben', 'Cem']));
trip.spend('Ben', 6000, equal(6000, everybody));
trip.spend('Cem', 2500, { Ana: 1000, Dia: 1500 });
console.log('wrong sum:', trip.spend('Dia', 900, { Ana: 400, Ben: 400 }) ? 'yes' : 'no');
console.log('balances:', trip.balances().map(([p, c]) => `${p} ${c}`).join(' '));
console.log('sum:', trip.balances().reduce((s, x) => s + x[1], 0));
for (const p of trip.settle()) console.log(`${p.from} gives ${p.to} ${p.cents}`);
