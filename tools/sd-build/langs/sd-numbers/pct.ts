//@note The text speaks of a line with minus signs that divides and rounds up. In TypeScript this is Math.ceil.
//@varies The mean is exactly 83.25. Python rounds this to the even digit and prints 83.2, and TypeScript rounds up and prints 83.3.
// Twenty response times in ms from one minute of a service. Compare the mean with the percentiles.
const times = [12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950];

function percentile(values: number[], p: number): number {
  // nearest rank: the smallest value that at least p percent of the values are at or below
  //@ sort needs this function, because without it JavaScript sorts numbers as if they were words.
  const ordered = [...values].sort((a, b) => a - b);
  const rank = Math.max(1, Math.ceil(p * ordered.length / 100));
  return ordered[rank - 1];
}

const mean = times.reduce((sum, t) => sum + t, 0) / times.length;
console.log(`mean ${mean.toFixed(1)} ms`);
for (const p of [50, 90, 95, 99]) {
  console.log(`p${String(p).padEnd(3)} ${percentile(times, p)} ms`);
}
console.log("2 of 20 requests were slow, and the mean hides them: it is neither typical nor worst");
