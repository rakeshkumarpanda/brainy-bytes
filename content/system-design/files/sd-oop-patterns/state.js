// 8.13 Object oriented design and patterns
// Program "state" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node state.js (Node.js 22 or newer).

// An order that accepts a wish only in the right state. The table is the whole rule.

const NEXT = {
  new: { pay: "paid", cancel: "cancelled" },
  paid: { cook: "cooking", cancel: "refunding" },
  cooking: { serve: "served" },
  refunding: { money_back: "cancelled" },
  served: {},
  cancelled: {},
};

class Order {
  state = "new";
  story = ["new"];

  can() {
    return Object.keys(NEXT[this.state]).sort();
  }

  do(wish) {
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
