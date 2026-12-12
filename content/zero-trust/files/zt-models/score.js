const stages = ["Traditional", "Initial", "Advanced", "Optimal"];
const answers = { "Identity": "Advanced", "Devices": "Initial", "Networks": "Traditional", "Applications and Workloads": "Initial", "Data": "Traditional" };
const scores = Object.fromEntries(Object.entries(answers).map(([p, s]) => [p, stages.indexOf(s)]));
const values = Object.values(scores);
const total = values.reduce((a, b) => a + b, 0);
console.log("total points:", total, "of", 3 * values.length);
console.log("percent:", Math.round(100 * total / (3 * values.length)));
const min = Math.min(...values);
console.log("lowest:", Object.keys(scores).filter(p => scores[p] === min).join(", "));
