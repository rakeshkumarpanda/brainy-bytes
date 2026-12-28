// 2.7 Search and typeahead
// Program "quality" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node quality.js (Node.js 22 or newer).

// Two versions of a search, one question, and pages that people have judged: 2 = just right, 1 = fine, 0 = wrong.
const judged = { A: 2, B: 1, C: 0, D: 0, E: 2, F: 0 };
const old = ["C", "A", "D", "B", "F"];
const newer = ["A", "E", "C", "B", "D"];

const good = (grades) => grades.filter((g) => g > 0).length;
const grades = (hits, k) => hits.slice(0, k).map((page) => judged[page]);

const precision = (hits, k) => good(grades(hits, k)) / k;
const recall = (hits, k) => good(grades(hits, k)) / good(Object.values(judged));

function dcg(grades) {
  return grades.reduce((sum, g, i) => sum + g / Math.log2(i + 2), 0);     // i starts at 0, and lower places count less
}

function ndcg(hits, k) {
  const best = Object.values(judged).sort((a, b) => b - a).slice(0, k);
  return dcg(grades(hits, k)) / dcg(best);              // 1 is a perfect order
}

for (const [name, hits] of [["old", old], ["new", newer]] ) {
  console.log(`${name} [${hits.join(", ")}] precision ${precision(hits, 5).toFixed(2)}  recall ${recall(hits, 5).toFixed(2)}  nDCG ${ndcg(hits, 5).toFixed(3)}`);
}
