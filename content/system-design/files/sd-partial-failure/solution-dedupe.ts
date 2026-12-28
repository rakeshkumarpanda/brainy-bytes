// 4.1 The trouble with distributed systems
// Assignment: A bank that recognises repeated requests. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-dedupe.ts (Node.js 22.18 or newer).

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

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("play(1000, 60, [[\"a\", 100, 0], [\"a\", 100, 5], [\"b\", 100, 6]])", "[900,900,800]", () => play(1000, 60, [["a", 100, 0], ["a", 100, 5], ["b", 100, 6]]));
  await bbCheck("play(1000, 60, [[\"a\", 100, 0], [\"b\", 50, 1], [\"a\", 100, 2]])", "[900,850,900]", () => play(1000, 60, [["a", 100, 0], ["b", 50, 1], ["a", 100, 2]]));
  await bbCheck("play(1000, 60, [[\"a\", 100, 0], [\"a\", 200, 5]])", "[900,\"key reused\"]", () => play(1000, 60, [["a", 100, 0], ["a", 200, 5]]));
  await bbCheck("play(50, 60, [[\"a\", 100, 0], [\"a\", 40, 1], [\"a\", 40, 2]])", "[\"refused\",10,10]", () => play(50, 60, [["a", 100, 0], ["a", 40, 1], ["a", 40, 2]]));
  await bbCheck("play(1000, 60, [[\"a\", 100, 0], [\"a\", 100, 60], [\"a\", 100, 61]])", "[900,900,800]", () => play(1000, 60, [["a", 100, 0], ["a", 100, 60], ["a", 100, 61]]));
}
bbMain();
