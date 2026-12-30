//== starter
function requestTime(rtt: number, dnsCached: boolean, reuse: boolean, cacheHit: boolean): number {
  // your code here
  return 0;
}
//== solution
function requestTime(rtt: number, dnsCached: boolean, reuse: boolean, cacheHit: boolean): number {
  let total = 0;
  if (!dnsCached) total += rtt + 20;
  if (!reuse) total += 2 * rtt;
  total += rtt / 2 + 6 + 1;
  if (!cacheHit) total += 10;
  total += rtt / 2;
  return total;
}
//== tests
requestTime(40, false, false, false)
requestTime(40, true, true, true)
requestTime(100, true, false, true)
requestTime(10, false, true, false)
