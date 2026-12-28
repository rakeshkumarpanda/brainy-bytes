//== starter
// tries is null when the step has no undo

function saga(steps) {
  // your code here
  return [];
}
//== solution
// tries is null when the step has no undo

function saga(steps) {
  const calls = [];
  const done = [];
  for (const step of steps) {
    const [name, ok] = step;
    calls.push(`do ${name}`);
    if (!ok) {
      for (const [old, , times] of done.reverse()) {
        if (times === null) calls.push(`person ${old}`);
        else calls.push(...Array(times).fill(`undo ${old}`));
      }
      return calls;
    }
    done.push(step);
  }
  return calls;
}
//== tests
saga([["flight", true, 1], ["hotel", true, 1]])
saga([["flight", true, 1], ["hotel", true, 2], ["car", false, 1]])
saga([["mail", true, null], ["car", false, 1]])
saga([["flight", false, 3], ["hotel", true, 1]])
saga([])
saga([["a", true, 1], ["b", true, null], ["c", true, 1], ["d", false, null]])
