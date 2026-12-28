//== starter
function circle(uses) {
  // A module that is not in uses gives undefined. uses[name] ?? [] helps.
  return ["your code here"];
}
//== solution
function circle(uses) {
  function reach(start) {
    const seen = new Set();
    const todo = [...(uses[start] ?? [])];
    while (todo.length > 0) {
      const m = todo.pop();
      if (!seen.has(m)) {
        seen.add(m);
        todo.push(...(uses[m] ?? []));
      }
    }
    return seen;
  }
  return Object.keys(uses).filter((m) => reach(m).has(m)).sort();
}
//== tests
circle({orders: ["catalogue"], payment: ["orders"], catalogue: []})
circle({orders: ["payment"], payment: ["orders"], reports: ["orders"]})
circle({a: ["b"], b: ["c"], c: ["a"], d: ["d"]})
circle({a: ["x"]})
