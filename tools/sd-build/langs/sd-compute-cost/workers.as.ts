//== starter
function workers(waiting: number, jobSeconds: number, maxWait: number, now: number, lowest: number, highest: number): number {
  // your code here
  return now;
}
//== solution
function workers(waiting: number, jobSeconds: number, maxWait: number, now: number, lowest: number, highest: number): number {
  let wanted = Math.ceil(waiting * jobSeconds / maxWait);
  if (wanted < now) wanted = now - 1;
  return Math.max(lowest, Math.min(highest, wanted));
}
//== tests
workers(1500, 0.1, 10, 10, 2, 50)
workers(0, 0.1, 10, 10, 2, 50)
workers(90000, 0.1, 10, 10, 2, 50)
workers(0, 0.1, 10, 2, 2, 50)
workers(101, 1, 10, 3, 2, 50)
