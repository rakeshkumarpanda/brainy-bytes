// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "late" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node late.ts (Node.js 22.18 or newer).

// Clicks of one ad: when it happened and when it reached us, in seconds. Minutes are closed, late clicks go aside.
const clicks = [[5, 6], [31, 33], [58, 61], [64, 65], [55, 72], [90, 91], [40, 200], [130, 131], [118, 140]];
const WAIT = 15;                                 // seconds that we wait after the end of a minute

type Counts = Record<number, number>;            // minute -> clicks

const live: Counts = {}, late: [minute: number, arrived: number][] = [];
for (const [happened, arrived] of clicks.toSorted((a, b) => a[1] - b[1])) {
  const minute = Math.floor(happened / 60);
  if (arrived <= (minute + 1) * 60 + WAIT) {
    live[minute] = (live[minute] ?? 0) + 1;      // the minute was still open
  } else {
    late.push([minute, arrived]);
  }
}
console.log("shown on the screen:", live);
console.log("came too late:      ", late);

const final = { ...live };
for (const [minute] of late) {                   // the nightly count reads everything again
  final[minute] = (final[minute] ?? 0) + 1;
}
console.log("on the bill:        ", final);
const correction: Counts = {};
for (const minute of Object.keys(final).map(Number)) {
  const missing = final[minute] - (live[minute] ?? 0);
  if (missing !== 0) correction[minute] = missing;
}
console.log("correction:         ", correction);
