// 4.3 Consistency: what readers may expect
// Program "score" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node score.ts (Node.js 22.18 or newer).

// The score of one football match, written goal by goal. Which answers may a reader get, and from which guarantee?
type Score = { home: number; away: number };

const text = (s: Score): string => `${s.home}:${s.away}`;

const goals = ["home", "away", "home", "home", "away"];
const history: Score[] = [{ home: 0, away: 0 }];
for (const team of goals) {
  const { home, away } = history.at(-1)!;
  history.push(team === "home" ? { home: home + 1, away } : { home, away: away + 1 });
}
console.log("the true history:", history.map(text).join("  "));

const now = history.length - 1;
const seen = 4;                                // this reader has already seen the state after goal 4
const homes = [...new Set(history.map(s => s.home))];
const aways = [...new Set(history.map(s => s.away))];

const allowed: Record<string, Score[]> = {
  "strong": [history[now]],
  "at most 2 behind": history.slice(now - 2),
  "monotonic": history.slice(seen),
  "prefix": history,
  "eventual": homes.flatMap(home => aways.map(away => ({ home, away }))),
};
for (const [name, scores] of Object.entries(allowed)) {
  console.log(`${name.padEnd(17)} ${String(scores.length).padStart(2)} possible: ${scores.map(text).join(" ")}`);
}
const real = new Set(history.map(text));
const never = allowed["eventual"].map(text).filter(s => !real.has(s));
console.log("scores that never existed:", never.join(" "));
