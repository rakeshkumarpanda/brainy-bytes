//== starter
// tries is null when the step has no undo
type Step = [name: string, ok: boolean, tries: number | null];

function saga(steps: Step[]): string[] {
  // your code here
  return [];
}
//== solution
// tries is null when the step has no undo
type Step = [name: string, ok: boolean, tries: number | null];

function saga(steps: Step[]): string[] {
  const calls: string[] = [];
  const done: Step[] = [];
  for (const step of steps) {
    const [name, ok] = step;
    calls.push(`do ${name}`);
    if (!ok) {
      for (const [old, , times] of done.reverse()) {
        if (times === null) calls.push(`person ${old}`);
        else calls.push(...Array<string>(times).fill(`undo ${old}`));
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
