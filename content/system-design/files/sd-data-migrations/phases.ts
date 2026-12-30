// 7.4 Changing data while the system runs
// Program "phases" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node phases.ts (Node.js 22.18 or newer).

// Four versions of a program share one table. Which of them may run side by side, and how far back can we go?
type Column = "name" | "full";
type Version = { name: string; reads: Column; writes: Column[] };

const VERSIONS: Version[] = [
  { name: "v1 knows only name     ", reads: "name", writes: ["name"] },
  { name: "v2 writes both         ", reads: "name", writes: ["name", "full"] },
  { name: "v3 reads the new one   ", reads: "full", writes: ["name", "full"] },
  { name: "v4 forgets the old one ", reads: "full", writes: ["full"] },
];
const short = (v: Version): string => v.name.slice(0, 2);

/** A row is written by one version and read by another: is the value there? */
function missing(writer: Version, reader: Version): boolean {
  const row = Object.fromEntries(writer.writes.map(column => [column, "Asha"]));
  return !(reader.reads in row);
}

console.log("may both run at the same time?");
for (const [i, j] of [[0, 1], [1, 2], [2, 3], [0, 2], [0, 3], [1, 3]]) {
  const a = VERSIONS[i], b = VERSIONS[j];
  const bad = missing(a, b) || missing(b, a);
  console.log(`  ${short(a)} with ${short(b)}: ${bad ? "no, a value would be missing" : "yes"}`);
}

console.log("the version on the left has written rows. Who can still read them?");
for (const w of VERSIONS) {
  console.log(`  ${w.name}`, VERSIONS.map(r => short(r) + (missing(w, r) ? " no " : " yes")).join(" "));
}
