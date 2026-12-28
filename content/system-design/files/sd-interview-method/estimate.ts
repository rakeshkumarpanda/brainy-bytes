// 1.5 The design interview method
// Program "estimate" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node estimate.ts (Node.js 22.18 or newer).

// Parcel tracking: from parcels a day to the numbers that shape the design.
const parcelsADay: number = 10_000_000;
const scansPerParcel: number = 12;
const looksPerParcel: number = 4;
const bytesPerScan: number = 200;
const keepDays: number = 90;
const copies: number = 3;
const DAY = 86_400;

// 4166.7 becomes "       4,167", with as many digits after the point as asked for.
function show(n: number, digits = 0): string {
  return n.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits }).padStart(12);
}

const scans = parcelsADay * scansPerParcel;
const looks = parcelsADay * looksPerParcel;
const terabytes = scans * bytesPerScan * keepDays / 1e12;
console.log(`scans a day         ${show(scans)}`);
console.log(`writes a second     ${show(scans / DAY)} on average`);
console.log(`writes in the peak  ${show(scans / 2 / (4 * 3600))} when half of them come in 4 hours`);
console.log(`reads a second      ${show(looks / DAY)} on average`);
console.log(`reads in the peak   ${show(looks / DAY * 5)} at five times the average`);
console.log(`new data a day      ${show(scans * bytesPerScan / 1e9)} GB`);
console.log(`data for ${keepDays} days    ${show(terabytes, 2)} TB, with ${copies} copies ${show(terabytes * copies, 1).trim()} TB`);
