//@note Python makes all orders of the four steps with itertools.permutations and throws out the impossible ones. Here a small function calls itself and builds only the possible ones: the next step is always the next one of A or the next one of B.
// Two customers change the same price. The program writes to the old store and then to the new one.
type Step = ["A" | "B", "old" | "new"];
type Store = { old: string | null; new: string | null };

function play(order: Step[]): Store {
  const store: Store = { old: null, new: null };
  for (const [who, where] of order) store[where] = who;
  return store;
}

/** All ways to mix the steps of two customers. Each of them keeps his own order. */
function mix(a: Step[], b: Step[]): Step[][] {
  if (a.length === 0 || b.length === 0) return [[...a, ...b]];
  return [
    ...mix(a.slice(1), b).map(rest => [a[0], ...rest]),
    ...mix(a, b.slice(1)).map(rest => [b[0], ...rest]),
  ];
}

const orders = mix([["A", "old"], ["A", "new"]], [["B", "old"], ["B", "new"]]);
let apart = 0;
for (const order of orders) {
  const end = play(order);
  const same = end.old === end.new;
  if (!same) apart++;
  const steps = order.map(step => step.join(" ")).join(", ");
  console.log(steps, "->", `old ${end.old}, new ${end.new}`, same ? "" : "  DIFFERENT");
}
console.log(`${apart} of ${orders.length} orders end apart, and nobody got an error`);

const crash = play([["A", "old"]]);                            // the program dies between its two writes
console.log("crash after the first write:", JSON.stringify(crash));

const log = ["A", "B"];                                        // the old store writes its diary in its own order
let copy: string | null = null;
for (const who of log) copy = who;
console.log("copied from the diary: old", log.at(-1) + ", new", copy);
