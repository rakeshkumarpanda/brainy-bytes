// 8.16 Mock interviews and the final exam
// Program "burst" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node burst.ts (Node.js 22.18 or newer).

// The last hour before the deadline, minute by minute. Uploads go to file storage, the check of each file waits in a line.
const arrive: number[] = [...Array(50).fill(1_000), ...Array(9).fill(4_444), 20_004];     // 110,000 of 200,000 students come in the last hour
const CHECKED = 100 * 60 / 2;                                // 100 workers, 2 seconds for each file
const show = (n: number): string => n.toLocaleString("en-US");

let waiting = 0, longest = 0, minute = 0;
while (minute < arrive.length || waiting > 0) {
  waiting += arrive[minute] ?? 0;
  waiting -= Math.min(waiting, CHECKED);
  longest = Math.max(longest, waiting);
  minute++;
  if ([50, 59, 60].includes(minute)) console.log(`minute ${minute}: ${show(waiting).padStart(6)} files wait for their check`);
}
const busiest = Math.max(...arrive);
console.log("handed in:", show(arrive.reduce((a, b) => a + b)), " busiest minute:", (busiest / 60).toFixed(0), "a second");
console.log("the last check is done", minute - arrive.length, "minutes after the deadline");
console.log("workers needed to check everything at once:", Math.ceil(busiest * 2 / 60));
