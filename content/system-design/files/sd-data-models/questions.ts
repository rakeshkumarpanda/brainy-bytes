// 3.2 Choosing a data model
// Program "questions" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node questions.ts (Node.js 22.18 or newer).

// The questions of one product with their rates. Which ones does each model answer with a single lookup?
type Question = { name: string; perSecond: number; answeredBy: string[] };

const questions: Question[] = [
  { name: "open one profile by its id", perSecond: 4_000, answeredBy: ["document", "key value", "tables"] },
  { name: "log in: find a person by email", perSecond: 300, answeredBy: ["tables"] },
  { name: "change the name of a company", perSecond: 1, answeredBy: ["tables"] },
  { name: "all people of one company", perSecond: 50, answeredBy: ["tables"] },
  { name: "friends of the friends of a person", perSecond: 20, answeredBy: ["graph"] },
];

const rate = (list: Question[]) => list.reduce((sum, question) => sum + question.perSecond, 0);
const total = rate(questions);
for (const model of ["key value", "document", "tables", "graph"]) {
  const good = questions.filter((question) => question.answeredBy.includes(model));
  const share = (100 * rate(good) / total).toFixed(1);
  console.log(`${model.padEnd(10)} answers ${good.length} of ${questions.length} questions directly, ${share}% of the traffic`);
}
