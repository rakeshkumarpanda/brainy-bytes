// 2.7 Search and typeahead
// Program "quality" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node quality.ts (Node.js 22.18 or newer).

// Two versions of a search, one question, and pages that people have judged: 2 = just right, 1 = fine, 0 = wrong.
const judged: Record<string, number> = { A: 2, B: 1, C: 0, D: 0, E: 2, F: 0 };
const old = ["C", "A", "D", "B", "F"];
const newer = ["A", "E", "C", "B", "D"];

const good = (grades: number[]): number => grades.filter((g) => g > 0).length;
const grades = (hits: string[], k: number): number[] => hits.slice(0, k).map((page) => judged[page]);

const precision = (hits: string[], k: number): number => good(grades(hits, k)) / k;
const recall = (hits: string[], k: number): number => good(grades(hits, k)) / good(Object.values(judged));

function dcg(grades: number[]): number {
  return grades.reduce((sum, g, i) => sum + g / Math.log2(i + 2), 0);     // i starts at 0, and lower places count less
}

function ndcg(hits: string[], k: number): number {
  const best = Object.values(judged).sort((a, b) => b - a).slice(0, k);
  return dcg(grades(hits, k)) / dcg(best);              // 1 is a perfect order
}

for (const [name, hits] of [["old", old], ["new", newer]] as const) {
  console.log(`${name} [${hits.join(", ")}] precision ${precision(hits, 5).toFixed(2)}  recall ${recall(hits, 5).toFixed(2)}  nDCG ${ndcg(hits, 5).toFixed(3)}`);
}
