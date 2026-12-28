//== starter
function firstBad(n: number, isBad: (version: number) => boolean): [version: number, calls: number] {
  // your code here
  return [0, 0];
}
//== solution
function firstBad(n: number, isBad: (version: number) => boolean): [version: number, calls: number] {
  let low = 1, high = n + 1, calls = 0;
  while (low < high) {
    const middle = Math.floor((low + high) / 2);
    calls++;
    if (isBad(middle)) high = middle;
    else low = middle + 1;
  }
  return [low <= n ? low : 0, calls];
}
//== tests
firstBad(8, v => v >= 6)
firstBad(1000, v => v >= 731)
firstBad(8, () => false)
firstBad(8, () => true)
firstBad(1, () => true)
