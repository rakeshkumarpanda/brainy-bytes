// 8.13 Object oriented design and patterns
// Program "state" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node state.ts (Node.js 22.18 or newer).

// An order that accepts a wish only in the right state. The table is the whole rule.
type State = "new" | "paid" | "cooking" | "refunding" | "served" | "cancelled";

const NEXT: Record<State, Record<string, State>> = {
  new:       { pay: "paid", cancel: "cancelled" },
  paid:      { cook: "cooking", cancel: "refunding" },
  cooking:   { serve: "served" },
  refunding: { money_back: "cancelled" },
  served:    {},
  cancelled: {},
};

class Order {
  state: State = "new";
  story: State[] = ["new"];

  can(): string[] {
    return Object.keys(NEXT[this.state]).sort();
  }

  do(wish: string): boolean {
    if (!this.can().includes(wish)) return false;
    this.state = NEXT[this.state][wish];
    this.story.push(this.state);
    return true;
  }
}

for (const wishes of ["pay cook cancel serve", "pay cancel cook money_back", "cook pay pay"]) {
  const order = new Order();
  const answers = wishes.split(" ").map((wish) => (order.do(wish) ? "yes" : "no"));
  console.log(wishes.padEnd(28) + answers.join(" ").padEnd(16) + order.story.join(" > "));
}
console.log("a paid order can:", Object.keys(NEXT.paid).sort());
