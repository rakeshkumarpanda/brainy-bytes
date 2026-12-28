// 8.4 Collaborative editing and offline sync
// Program "estimate" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node estimate.ts (Node.js 22.18 or newer).

// Editing together in numbers: whole documents against small changes.
const openDocs = 2_000_000;               // open in the busy hour
const people = 3_000_000;                 // looking at them, 1.5 for each document
const typing = people / 10;               // really typing in this moment
const bundles = 2;                        // each of them sends 2 bundles of keystrokes per second
const DOC = 100_000, CHANGE = 100;        // bytes

const changes = typing * bundles;
const show = (n: number) => n.toLocaleString("en-US").padStart(10);

console.log(`changes            ${show(changes)} per second`);
console.log(`as whole documents ${show(changes * DOC / 1e9)} GB per second`);
console.log(`as small changes   ${show(changes * CHANGE / 1e6)} MB per second, ${(DOC / CHANGE).toLocaleString("en-US")} times less`);
console.log(`document servers   ${show(openDocs / 20_000)} if one takes care of 20,000 open documents`);
const day = changes / 5 * CHANGE * 86_400;
console.log(`history            ${(day / 1e12).toFixed(1).padStart(10)} TB per day, with an average of a fifth of the busy hour`);
