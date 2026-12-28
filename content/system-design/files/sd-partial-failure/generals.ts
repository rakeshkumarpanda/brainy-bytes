// 4.1 The trouble with distributed systems
// Program "generals" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node generals.ts (Node.js 22.18 or newer).

// Two generals talk through messengers who may be caught. Can any fixed number of letters make both sure?
type Got = { A: number; B: number };           // how many letters each general has received

/** Letter 1 goes from A to B, letter 2 back, and so on. The first caught letter ends the exchange. */
function play(letters: number, caught: number): Got {
  const got: Got = { A: 0, B: 0 };
  for (let n = 1; n <= letters; n++) {
    if (n === caught) break;
    got[n % 2 === 1 ? "B" : "A"]++;
  }
  return got;
}

/** The rule: attack if you have received every letter that you were waiting for. */
function attacks(who: "A" | "B", letters: number, got: Got): boolean {
  const due = Math.floor(who === "B" ? (letters + 1) / 2 : letters / 2);
  return got[who] === due;
}

for (const letters of [1, 2, 3, 4, 7]) {
  const bad: string[] = [];
  for (let caught = 1; caught <= letters; caught++) {
    const got = play(letters, caught);
    const a = attacks("A", letters, got), b = attacks("B", letters, got);
    if (a !== b) bad.push(`letter ${caught} caught: ${a ? "A" : "B"} attacks alone`);
  }
  console.log(letters, "letters ->", bad.join(", "));
}
