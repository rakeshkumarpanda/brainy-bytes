// A line between two halves is cut for 10 of 60 seconds. What do users on both sides get?
type Change = { second: number; n: number };   // when it was made, and its number
type Side = Map<number, Change>;               // the last change of each of 5 records

function newer(a: Change | undefined, b: Change | undefined): Change {
  if (!a || !b) return (a ?? b)!;
  return a.n > b.n ? a : b;                    // the numbers rise with the time
}

function day(refuse: boolean, cut = [20, 30], perSecond = [7, 3]): { served: number; refused: number; conflicts: number } {
  let big: Side = new Map(), small: Side = new Map();
  let served = 0, refused = 0, n = 0, conflicts = 0;
  for (let second = 0; second < 60; second++) {
    const apart = cut[0] <= second && second < cut[1];
    if (second === cut[1]) {                   // the line is back: compare and join
      //@ A record is in conflict when both sides changed it during the cut, each in its own way.
      conflicts = [...big].filter(([record, change]) => {
        const other = small.get(record);
        return other && change.n !== other.n && change.second >= cut[0] && other.second >= cut[0];
      }).length;
      const joined = new Map([...big.keys(), ...small.keys()].map(record => [record, newer(big.get(record), small.get(record))]));
      big = new Map(joined);
      small = new Map(joined);
    }
    for (const [side, count] of [[big, perSecond[0]], [small, perSecond[1]]] as const) {
      for (let i = 0; i < count; i++) {
        n += 1;
        const record = n % 5;
        if (apart && refuse && side === small) {
          refused += 1;                        // this side has no majority
          continue;
        }
        served += 1;
        for (const copy of apart ? [side] : [big, small]) copy.set(record, { second, n });
      }
    }
  }
  return { served, refused, conflicts };
}

for (const refuse of [true, false]) {
  const d = day(refuse);
  console.log(`${refuse ? "the minority refuses:" : "both sides go on:    "}   served ${d.served}, refused ${d.refused}, records in conflict ${d.conflicts}`);
}

console.log();
console.log("no cut at all: how long does one write take?");
const toCopy = [2, 70, 140];                   // ms there and back to each of three copies
console.log("  answer after the nearest copy:", Math.min(...toCopy), "ms");
//@ sort() alone would compare numbers as text, so it gets a function that compares them as numbers.
console.log("  answer after a majority:      ", toCopy.toSorted((a, b) => a - b)[1], "ms");
