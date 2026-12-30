// 8.3 Chat and presence
// Program "estimate" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node estimate.ts (Node.js 22.18 or newer).

// Chat in numbers: asking all the time against keeping a line open.
const people = 100_000_000;            // write or read on a normal day
const online = 20_000_000;             // have the app open at the same moment in the evening
const messages = 40;                   // sent by each person per day
const DAY = 86_400;

const polls = online / 2;                                 // everybody asks every 2 seconds
const sent = people * messages / DAY * 5;                 // busy hour

// Writes 231481.48 as 231,481.
const whole = (x: number) => Math.round(x).toLocaleString("en-US");

console.log(`questions by polling  ${whole(polls).padStart(12)} per second, ${whole(polls / 3000)} app servers`);
console.log(`messages              ${whole(sent).padStart(12)} per second in the busy hour`);
console.log(`questions without any news: ${((1 - sent / polls) * 100).toFixed(1)}%`);
console.log(`open lines            ${whole(online).padStart(12)} on ${whole(online / 100_000)} gateways of 100,000 lines`);
console.log(`signs of life         ${whole(online / 30).padStart(12)} per second, one per line every 30 seconds`);
const size = people * messages * 200;
console.log(`text per day          ${(size / 1e12).toFixed(1)} TB, per year with 3 copies ${whole(size * 365 * 3 / 1e12)} TB`);
