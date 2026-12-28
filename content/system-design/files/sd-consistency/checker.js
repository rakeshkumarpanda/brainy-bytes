// 4.3 Consistency: what readers may expect
// Program "checker" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node checker.js (Node.js 22 or newer).

// Is this history linearizable? Try every order that respects real time.

const write = (who, value, start, end) => ({ who, kind: "write", value, start, end });
const read = (who, value, start, end) => ({ who, kind: "read", value, start, end });

/** Returns one good order of the operations, or null. */
function explain(todo, value = 0, order = []) {
  if (todo.length === 0) return order;
  const firstEnd = Math.min(...todo.map(op => op.end));
  for (const op of todo) {
    if (op.start > firstEnd) continue;                         // another one was over before this one began
    if (op.kind === "read" && op.value !== value) continue;    // a read must return the current value
    const rest = todo.filter(o => o !== op);
    const found = explain(rest, op.value, [...order, op]);
    if (found) return found;
  }
  return null;
}

const stories = {
  one: [write("Asha", 1, 0, 6), read("Bilal", 1, 2, 4), read("Chen", 1, 5, 8)],
  two: [write("Asha", 1, 0, 6), read("Bilal", 0, 1, 5), read("Chen", 1, 2, 4)],
  three: [write("Asha", 1, 0, 9), read("Bilal", 1, 2, 4), read("Chen", 0, 5, 8)],
};
for (const [name, history] of Object.entries(stories)) {
  const order = explain(history);
  if (order) console.log(`${name}: ok, ${order.map(op => `${op.who} ${op.kind}s ${op.value}`).join(", ")}`);
  else console.log(`${name}: NOT linearizable`);
}
