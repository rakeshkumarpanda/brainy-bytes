// 8.15 Staff level design
// Program "plan" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node plan.ts (Node.js 22.18 or newer).

// Which work decides when the programme ends? Weeks and dependencies of the example.
type Work = Map<string, { weeks: number; needs: string[] }>;

const work: Work = new Map([
  ["agree on the design", { weeks: 3, needs: [] }],
  ["build the new login", { weeks: 8, needs: ["agree on the design"] }],
  ["write the tool", { weeks: 5, needs: ["agree on the design"] }],
  ["pilot with payments", { weeks: 4, needs: ["build the new login"] }],
  ["move seven easy teams", { weeks: 6, needs: ["write the tool", "pilot with payments"] }],
  ["move the old app", { weeks: 9, needs: ["pilot with payments"] }],
  ["switch off", { weeks: 2, needs: ["move seven easy teams", "move the old app"] }],
]);

function plan(work: Work): { weeks: number; path: string[] } {
  const end = new Map<string, number>(), before = new Map<string, string | undefined>();
  const latest = (names: Iterable<string>): string | undefined => {      // the piece that ends last
    let last: string | undefined;
    for (const name of names) if (last === undefined || end.get(name)! > end.get(last)!) last = name;
    return last;
  };
  for (const [name, { weeks, needs }] of work) {             // the list is written so that needs come first
    const last = latest(needs);
    before.set(name, last);
    end.set(name, (last ? end.get(last)! : 0) + weeks);
  }
  const path: string[] = [];
  for (let name = latest(end.keys()); name; name = before.get(name)) path.unshift(name);
  return { weeks: Math.max(...end.values()), path };
}

const { weeks, path } = plan(work);
console.log(weeks, "weeks:", path.join(" > "));
for (const [name, piece] of work) {
  const changed = new Map(work).set(name, { ...piece, weeks: piece.weeks + 3 });
  console.log(`three weeks late: ${name.padEnd(22)} the end moves by ${plan(changed).weeks - weeks}`);
}
