//== starter
function may(facts: [who: string, what: string][], person: string, thing: string): string[] | null {
  // your code here
  return [];
}
//== solution
function may(facts: [who: string, what: string][], person: string, thing: string): string[] | null {
  const sorted = [...facts].sort((a, b) => (a[1] < b[1] ? -1 : 1));
  let chains = [[person]];                                // in alphabetical order on every level
  const seen = new Set([person]);
  while (chains.length > 0) {
    const longer: string[][] = [];
    for (const chain of chains) {
      for (const [who, what] of sorted) {
        if (who !== chain[chain.length - 1] || seen.has(what)) continue;
        if (what === thing) return [...chain, what];
        seen.add(what);
        longer.push([...chain, what]);
      }
    }
    chains = longer;
  }
  return null;
}
//== tests
may([["carl", "leads"], ["leads", "team"], ["team", "tea"], ["tea", "plan"]], "carl", "plan")
may([["carl", "leads"], ["team", "tea"], ["tea", "plan"]], "carl", "plan")
may([["a", "g"], ["g", "h"], ["h", "g"], ["h", "d"]], "a", "d")
may([["a", "z"], ["a", "b"], ["z", "d"], ["b", "d"]], "a", "d")
may([["a", "b"], ["b", "c"], ["c", "d"], ["a", "z"], ["z", "d"]], "a", "d")
may([["g", "h"], ["h", "g"]], "a", "g")
