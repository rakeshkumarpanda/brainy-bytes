// 8.13 Object oriented design and patterns
// Assignment: A card with a daily limit. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-cardbox.ts (Node.js 22.18 or newer).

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
  await bbCheck("play(new LimitCard(2000, 800), [[\"pay\", 650], [\"pay\", 250], [\"pay\", 150], [\"balance\"]])", "[true,false,true,1200]", () => play(new LimitCard(2000, 800), [["pay", 650], ["pay", 250], ["pay", 150], ["balance"]]));
  await bbCheck("play(new LimitCard(2000, 800), [[\"pay\", 800], [\"pay\", 1], [\"newDay\"], [\"pay\", 800], [\"balance\"]])", "[true,false,null,true,400]", () => play(new LimitCard(2000, 800), [["pay", 800], ["pay", 1], ["newDay"], ["pay", 800], ["balance"]]));
  await bbCheck("play(new LimitCard(100, 800), [[\"pay\", 200], [\"pay\", -5], [\"topUp\", -5], [\"topUp\", 200], [\"pay\", 300], [\"balance\"]])", "[false,false,false,true,true,0]", () => play(new LimitCard(100, 800), [["pay", 200], ["pay", -5], ["topUp", -5], ["topUp", 200], ["pay", 300], ["balance"]]));
}
bbMain();
