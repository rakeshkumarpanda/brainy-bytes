// 8.1 URL shortener and pastebin
// Program "estimate" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node estimate.ts (Node.js 22.18 or newer).

// The shortener in numbers. Everything in the first block is an assumption that you should say aloud.
const newLinksAMonth = 100_000_000;
const clicksPerLink = 100;
const bytesPerLink = 500;
const years = 5;

const DAY = 86_400;
const writes = newLinksAMonth / (30 * DAY);
const reads = writes * clicksPerLink;
const links = newLinksAMonth * 12 * years;

const whole = (x: number) => Math.round(x).toLocaleString("en-US");      // 19290.1 becomes 19,290

console.log(`new links   ${whole(writes).padStart(8)} per second`);
console.log(`clicks      ${whole(reads).padStart(8)} per second, ${whole(reads * 5)} in the busy hour`);
console.log(`links kept  ${whole(links / 1e9).padStart(8)} billion after ${years} years, ${(links * bytesPerLink / 1e12).toFixed(0)} TB`);
console.log();
console.log("length   possible codes   used after five years   one guess in ... is right");
for (const length of [5, 6, 7, 8, 11]) {
  const codes = 62 ** length;
  const used = links / codes;
  const size = codes.toExponential(2).replace(/\+(\d)$/, "+0$1");        // 9.16e+8 becomes 9.16e+08
  const share = `${(Math.min(used, 1) * 100).toFixed(4)}%`;
  const guess = used >= 1 ? "every one" : whole(1 / used);
  console.log(`${String(length).padStart(6)}   ${size.padStart(14)}   ${share.padStart(21)}   ${guess}`);
}
