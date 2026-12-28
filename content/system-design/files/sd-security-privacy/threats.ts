// 7.8 Security and privacy architecture
// Program "threats" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node threats.ts (Node.js 22.18 or newer).

// From a drawing to a list of questions: every part, every kind of threat that fits it, the most exposed parts first.
const KIND = { person: "SR", process: "STRIDE", store: "TRID", flow: "TID" };
const NAME: Record<string, string> = { S: "spoofing", T: "tampering", R: "repudiation", I: "disclosure", D: "denial", E: "privilege" };

type Part = [name: string, kind: keyof typeof KIND, outside: number, harm: number];

const parts: Part[] = [
  ["customer", "person", 0, 2], ["customer to app", "flow", 1, 3], ["app", "process", 1, 3],
  ["app to database", "flow", 0, 3], ["database", "store", 0, 3], ["test copy of the data", "store", 1, 3],
];
// name, kind, does it touch the outside world (0 or 1), how bad is a loss (1 to 3)

const rows = parts.map(([name, kind, outside, harm]) => ({ weight: harm * (1 + outside), name, letters: [...KIND[kind]] }));
rows.sort((a, b) => b.weight - a.weight || (a.name < b.name ? 1 : -1));
console.log("questions in all:", rows.flatMap(r => r.letters).length);
for (const { weight, name, letters } of rows) {
  console.log(`${weight}  ${name}: ${letters.map(x => NAME[x]).join(", ")}`);
}
