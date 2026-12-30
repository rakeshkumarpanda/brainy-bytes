// 3.1 Database basics for design
// Program "orders_of_events" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node orders_of_events.ts (Node.js 22.18 or newer).

// Two buyers, each with two steps: read the number of seats, then write the number minus one.
// We try every possible order of the four steps and look at what is left of 10 seats.
function* permutations(steps: string[]): Generator<string[]> {
  if (steps.length === 0) yield [];
  for (const first of steps) {
    for (const rest of permutations(steps.filter((step) => step !== first))) yield [first, ...rest];
  }
}

let good = 0, bad = 0;
for (const order of permutations(["A reads", "A writes", "B reads", "B writes"])) {
  if (order.indexOf("A reads") > order.indexOf("A writes") || order.indexOf("B reads") > order.indexOf("B writes")) {
    continue;                              // a buyer always reads before writing
  }
  let seats = 10;
  const seen: Record<string, number> = {};
  for (const step of order) {
    const [who, what] = step.split(" ");
    if (what === "reads") seen[who] = seats;
    else seats = seen[who] - 1;
  }
  if (seats === 8) good++;
  else bad++;
  console.log(order.join(", "), "->", seats, "left", seats === 8 ? "" : "(wrong)");
}
console.log("right:", good, " wrong:", bad);
