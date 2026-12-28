//== starter
type Expense = [payer: string, cents: number, people: string[]];
type Payment = [from: string, to: string, cents: number];

function settle(expenses: Expense[]): Payment[] {
  // your code here
  return [["", "", 0]];
}
//== solution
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
//== tests
settle([["Ana", 9000, ["Ana", "Ben", "Cem"]]])
settle([["Ana", 1000, ["Ana", "Ben", "Cem"]], ["Ben", 100, ["Cem"]]])
settle([["Ana", 500, ["Ben"]], ["Ben", 500, ["Ana"]]])
settle([["Ana", 500, ["Ben"]], ["Ben", 500, ["Cem"]]])
