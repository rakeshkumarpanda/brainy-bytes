// 4.2 Time, order and unique ids
// Program "ntp" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node ntp.ts (Node.js 22.18 or newer).

// How a computer asks for the time. The server is right, our clock is 300 ms behind.
/** All in ms. Returns what the computer calculates from its four readings. */
function ask(there: number, inside: number, back: number, ourError = -300) {
  const trueTime = 10_000;                      // the true time when we ask
  const t1 = trueTime + ourError;               // our clock, when the question leaves
  const t2 = trueTime + there;                  // clock of the server, when it arrives
  const t3 = t2 + inside;                       // clock of the server, when the answer leaves
  const t4 = t3 + back + ourError;              // our clock, when the answer arrives
  const travel = (t4 - t1) - (t3 - t2);
  const offset = ((t2 - t1) + (t3 - t4)) / 2;
  return [t1, t2, t3, t4, travel, offset];
}

const widths = [7, 6, 8, 7, 7, 7, 9, 13, 17];
console.log("  there  back      t1     t2     t3     t4   travel   correction   still wrong by");
for (const [there, back] of [[20, 20], [100, 100], [20, 100], [10, 210]]) {
  const results = ask(there, 5, back);
  const line = [there, back, ...results, 300 - results[5]];
  console.log(line.map((x, i) => String(x).padStart(widths[i])).join("") + " ms");
}

console.log();
for (const ppm of [20, 50, 200]) {
  const day = (ppm * 86400 / 1000).toFixed(1).padStart(7), half = (ppm * 30 / 1000).toFixed(1).padStart(4);
  console.log(`a clock that is ${String(ppm).padStart(3)} millionths too fast gains ${day} ms a day, ${half} ms in 30 seconds`);
}
