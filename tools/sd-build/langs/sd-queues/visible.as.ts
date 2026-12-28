//== starter
function deliveries(job: number, timeout: number, crashes: (number | null)[]): number {
  // your code here. null in crashes means that this worker never crashes
  return 0;
}
//== solution
function deliveries(job: number, timeout: number, crashes: (number | null)[]): number {
  let firstAck = Infinity;
  let count = 0;
  while (count * timeout < firstAck) {
    const start = count * timeout;
    const crash = crashes[count] ?? Infinity;      // never, also after the end of the list
    count += 1;
    if (crash >= job) firstAck = Math.min(firstAck, start + job);
  }
  return count;
}
//== tests
deliveries(4, 6, [])
deliveries(4, 6, [2])
deliveries(9, 6, [])
deliveries(6, 6, [null])
deliveries(4, 6, [1, 3, 0])
deliveries(13, 6, [])
