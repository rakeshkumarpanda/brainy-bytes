// 7.2 SLOs, incidents and postmortems
// Program "where" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node where.ts (Node.js 22.18 or newer).

// One minute of a shop, seen from two places. The app server crashed for a part of it.
type Result = "ok" | "slow" | "error" | "refused";
const repeat = (result: Result, n: number): Result[] => Array(n).fill(result);

// refused: nobody was there to answer
const requests = [...repeat("ok", 940), ...repeat("slow", 20), ...repeat("error", 10), ...repeat("refused", 30)];

const seenByApp = requests.filter(r => r !== "refused");     // a dead program writes no log
const seenByBalancer = requests;                             // it saw everybody who came to the door

const share = (good: number, total: number): string => `${(100 * good / total).toFixed(2)} percent of ${total}`;
const isUp = (r: Result): boolean => r !== "error" && r !== "refused";

console.log("availability, app log      :", share(seenByApp.filter(isUp).length, seenByApp.length));
console.log("availability, load balancer:", share(seenByBalancer.filter(isUp).length, seenByBalancer.length));
console.log("good means answered AND quick:", share(requests.filter(r => r === "ok").length, requests.length));
