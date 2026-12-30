//== starter
function makeIds(times: number[], machine: number, patience: number): (number | null)[] {
  // your code here
  return [];
}
//== solution
function makeIds(times: number[], machine: number, patience: number): (number | null)[] {
  let last = -1, counter = 0;
  const out: (number | null)[] = [];
  for (const now of times) {
    if (last - now > patience) {
      out.push(null);
      continue;
    }
    if (now > last) {
      last = now;
      counter = 0;
    } else {
      counter++;
      if (counter === 16) {
        last++;
        counter = 0;
      }
    }
    out.push(last * 1024 + machine * 16 + counter);
  }
  return out;
}
//== tests
makeIds([5, 5, 6], 3, 0)
makeIds([10, 8, 10], 0, 5)
makeIds([10, 2, 11], 0, 5)
makeIds(Array(18).fill(1), 1, 1).slice(-3)
new Set(makeIds(Array(100).fill(1), 1, 99)).size
