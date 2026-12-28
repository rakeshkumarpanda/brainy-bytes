//== starter
function apply(writes) {
  // your code here
  return [-1, []];
}
//== solution
function apply(writes) {
  let active = 0;
  const known = new Set(), deleted = new Set();
  for (const [plan, action] of writes) {
    if (action === "set") {
      known.add(plan);
      if (plan > active) active = plan;
    } else {
      for (const old of [...known].filter(p => p < plan && p !== active)) {
        deleted.add(old);
        known.delete(old);
      }
    }
  }
  return [active, [...deleted].sort((a, b) => a - b)];
}
//== tests
apply([[1, "set"], [4, "set"], [2, "set"], [4, "clean"]])
apply([[1, "set"], [3, "clean"]])
apply([[2, "set"], [1, "set"]])
apply([])
apply([[1, "set"], [2, "set"], [3, "set"], [3, "clean"], [5, "set"], [5, "clean"]])
