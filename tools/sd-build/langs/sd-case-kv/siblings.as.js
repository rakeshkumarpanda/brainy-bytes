//== starter
function survivors(versions) {
  // your code here
  return ["?"];
}
//== solution
function survivors(versions) {
  const kept = new Map();                    // the sorted names of a version -> its value
  for (const [seen, value] of versions) {
    const isOld = versions.some(([other]) => other.length > seen.length && seen.every((name) => other.includes(name)));
    if (!isOld) kept.set([...seen].sort().join(" "), value);
  }
  return [...kept.values()].sort();
}
//== tests
survivors([[["C1"], "tea"], [["C1", "C2"], "tea milk"], [["C1", "C3"], "tea salt"]])
survivors([[["C1", "C2"], "tea milk"], [["C1", "C2", "C3", "C4"], "all"], [["C3", "C1"], "tea salt"]])
survivors([[["A1"], "x"], [["A1"], "x"]])
survivors([[["A1"], "x"], [["B1"], "a"]])
survivors([])
