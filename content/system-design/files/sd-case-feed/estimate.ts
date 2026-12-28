// 8.2 News feed and notifications
// Program "estimate" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node estimate.ts (Node.js 22.18 or newer).

// The feed in numbers: is it cheaper to deliver every post or to collect at every reading?
const people = 100_000_000;                 // open the app on a normal day
const opens = 10;                           // feeds opened by each of them per day
const posts = 20_000_000;                   // new posts per day
const followers = 200, follows = 200;       // on average
const DAY = 86_400;

const reads = people * opens / DAY;
const writes = posts / DAY;
const deliver = writes * followers;
const collect = reads * follows;

// Writes 11574.07 as 11,574, with spaces in front.
const whole = (x: number) => Math.round(x).toLocaleString("en-US").padStart(12);

console.log(`feeds opened      ${whole(reads)} per second, ${whole(reads * 5)} in the busy hour`);
console.log(`new posts         ${whole(writes)} per second, ${whole(writes * 5)} in the busy hour`);
console.log(`deliver: writes   ${whole(deliver)} per second, ${whole(deliver * 5)} in the busy hour`);
console.log(`collect: looks    ${whole(collect)} per second, ${whole(collect * 5)} in the busy hour`);
console.log(`collecting is ${(collect / deliver).toFixed(0)} times as much work`);
console.log(`stored feeds      ${(people * 800 * 16 / 1e12).toFixed(2)} TB for 800 entries of 16 bytes each`);
