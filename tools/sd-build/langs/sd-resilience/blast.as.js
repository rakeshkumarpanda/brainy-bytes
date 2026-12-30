//== starter

function blast(hands, bad) {
  // your code here
  return { down: [], part: [], fine: ["?"] };
}
//== solution

function blast(hands, bad) {
  const dead = new Set(hands[bad]);
  const out = { down: [], part: [], fine: [] };
  for (const name of Object.keys(hands).sort()) {
    if (name === bad) continue;
    const lost = hands[name].filter((server) => dead.has(server)).length;
    const kind = lost === 0 ? "fine" : lost === hands[name].length ? "down" : "part";
    out[kind].push(name);
  }
  return out;
}
//== tests
blast({ a: [1, 4], b: [1, 2], c: [4, 1], d: [5, 6] }, "a")
blast({ a: [1, 2], b: [1, 2], c: [3, 4], d: [3, 4] }, "c")
blast({ a: [1] }, "a")
