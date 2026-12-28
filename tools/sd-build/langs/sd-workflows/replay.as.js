//== starter
/** The journal goes from the number of a step to its name: { 1: "a", 2: "b" } */

function run(program, journal, crash) {
  // your code here
  return [[], { ...journal }, "done"];
}
//== solution
/** The journal goes from the number of a step to its name: { 1: "a", 2: "b" } */

function run(program, journal, crash) {
  const calls = [], notes = { ...journal };
  for (const [i, name] of program.entries()) {
    const nr = i + 1;
    if (nr in notes) {
      if (notes[nr] !== name) return [calls, notes, "mismatch"];
      continue;
    }
    calls.push(name);
    if (nr === crash) return [calls, notes, "dead"];
    notes[nr] = name;
  }
  return [calls, notes, "done"];
}
//== tests
run(["a", "b"], {})
run(["a", "b", "c"], {}, 2)
run(["a", "b", "c"], { 1: "a" })
run(["x", "a", "b"], { 1: "a" })
run(["a", "b"], { 1: "a", 2: "b" }, 1)
