//== starter
function handled(total: number, every: number, crashes: number[]): number[] {
  // your code here
  return new Array(total).fill(0);
}
//== solution
function handled(total: number, every: number, crashes: number[]): number[] {
  const times: number[] = new Array(total).fill(0);
  let saved = 0;
  for (const crash of [...crashes, Infinity]) {               // the last run never crashes
    let place = saved;
    for (let done = 1; place < total; done++) {
      times[place] += 1;
      place += 1;
      if (done === crash) break;                              // the work is done, and the place is not saved yet
      if (done % every === 0) saved = place;
      if (place === total) return times;
    }
  }
  return times;
}
//== tests
handled(5, 2, [])
handled(5, 2, [3])
handled(6, 3, [2, 2])
handled(6, 1, [2])
handled(4, 10, [4, 4])
handled(3, 2, [9])
