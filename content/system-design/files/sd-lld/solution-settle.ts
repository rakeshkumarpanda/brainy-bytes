// 8.14 The low level design round
// Assignment: Settle the debts of a group. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-settle.ts (Node.js 22.18 or newer).

type Expense = [payer: string, cents: number, people: string[]];
type Payment = [from: string, to: string, cents: number];

function settle(expenses: Expense[]): Payment[] {
  const balance = new Map<string, number>();
  const add = (person: string, cents: number) => balance.set(person, (balance.get(person) ?? 0) + cents);
  for (const [payer, cents, people] of expenses) {
    add(payer, cents);
    const share = Math.floor(cents / people.length), rest = cents % people.length;
    people.forEach((person, i) => add(person, -share - (i < rest ? 1 : 0)));
  }
  const names = [...balance.keys()].sort();            // in the order of the alphabet, so the first of two equal ones wins
  const plan: Payment[] = [];
  while (names.length > 0) {
    const poor = names.reduce((a, b) => (balance.get(b)! < balance.get(a)! ? b : a));
    const rich = names.reduce((a, b) => (balance.get(b)! > balance.get(a)! ? b : a));
    const cents = Math.min(-balance.get(poor)!, balance.get(rich)!);
    if (cents <= 0) break;
    add(poor, cents);
    add(rich, -cents);
    plan.push([poor, rich, cents]);
  }
  return plan;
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
  await bbCheck("settle([[\"Ana\", 9000, [\"Ana\", \"Ben\", \"Cem\"]]])", "[[\"Ben\",\"Ana\",3000],[\"Cem\",\"Ana\",3000]]", () => settle([["Ana", 9000, ["Ana", "Ben", "Cem"]]]));
  await bbCheck("settle([[\"Ana\", 1000, [\"Ana\", \"Ben\", \"Cem\"]], [\"Ben\", 100, [\"Cem\"]]])", "[[\"Cem\",\"Ana\",433],[\"Ben\",\"Ana\",233]]", () => settle([["Ana", 1000, ["Ana", "Ben", "Cem"]], ["Ben", 100, ["Cem"]]]));
  await bbCheck("settle([[\"Ana\", 500, [\"Ben\"]], [\"Ben\", 500, [\"Ana\"]]])", "[]", () => settle([["Ana", 500, ["Ben"]], ["Ben", 500, ["Ana"]]]));
  await bbCheck("settle([[\"Ana\", 500, [\"Ben\"]], [\"Ben\", 500, [\"Cem\"]]])", "[[\"Cem\",\"Ana\",500]]", () => settle([["Ana", 500, ["Ben"]], ["Ben", 500, ["Cem"]]]));
}
bbMain();
