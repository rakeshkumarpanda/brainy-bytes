// 1.3 Latency numbers, percentiles and estimation
// Program "estimate" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node estimate.ts (Node.js 22.18 or newer).

// Back of the envelope for a photo sharing app. Round hard, write every input next to the answer.
const dau = 50_000_000;            // daily active users
const uploadsEach = 2;             // photos uploaded per user per day
const viewsPerUpload = 20;         // each photo is viewed this many times
const photoKb = 200;               // average stored size
const peak = 3;                    // the busiest hour is about 3 times the average
const years = 5;
const copies = 3;                  // stored three times for safety

const uploadsDay = dau * uploadsEach;
const writeQps = uploadsDay / 86_400;
const readQps = writeQps * viewsPerUpload;
const storageYear = uploadsDay * photoKb * 1_000 * 365 * copies;
const egress = readQps * peak * photoKb * 1_000;

const whole = (n: number) => Math.round(n).toLocaleString("en-US");
console.log(`uploads a day      ${whole(uploadsDay)}`);
console.log(`writes per second  ${whole(writeQps)} average, ${whole(writeQps * peak)} at peak`);
console.log(`reads per second   ${whole(readQps)} average, ${whole(readQps * peak)} at peak`);
console.log(`storage a year     ${(storageYear / 1e15).toFixed(1)} PB with ${copies} copies`);
console.log(`storage in ${years} years ${(storageYear * years / 1e15).toFixed(0)} PB`);
console.log(`peak egress        ${(egress * 8 / 1e9).toFixed(0)} Gbit/s`);
