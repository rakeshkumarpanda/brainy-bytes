// 3.5 Replication
// Program "quorum" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node quorum.ts (Node.js 22.18 or newer).

// Every possible group of writers against every possible group of readers. How many pairs have no member in common?
function* combinations(n: number, size: number, from = 0): Generator<number[]> {
  if (size === 0) {
    yield [];
    return;
  }
  for (let first = from; first < n; first++) {
    for (const rest of combinations(n, size - 1, first + 1)) yield [first, ...rest];
  }
}

/** How many pairs of a write group and a read group have no member in common? */
function groups(n: number, w: number, r: number): [number, number] {
  let apart = 0, total = 0;
  for (const wrote of combinations(n, w)) {
    for (const asked of combinations(n, r)) {
      total++;
      if (!asked.some(copy => wrote.includes(copy))) apart++;
    }
  }
  return [apart, total];
}

const pad = (value: number | string, width: number) => String(value).padStart(width);

console.log(" N W R   pairs without a common copy   down copies that writing / reading survives");
for (const [n, w, r] of [[3, 1, 1], [3, 2, 1], [3, 2, 2], [3, 3, 1], [5, 3, 2], [5, 3, 3]] as const) {
  const [apart, total] = groups(n, w, r);
  const percent = (100 * apart / total).toFixed(0) + "%";
  console.log(` ${n} ${w} ${r}   ${pad(apart, 3)} of ${pad(total, 3)} = ${pad(percent, 4)}                ${n - w} / ${n - r}`);
}

// a majority read when the write reached only one copy before the writer crashed
console.log();
const versions = [2, 1, 1];
for (const asked of combinations(3, 2)) {
  console.log("asked copies", asked.map(i => i + 1), "-> version", Math.max(...asked.map(i => versions[i])));
}
