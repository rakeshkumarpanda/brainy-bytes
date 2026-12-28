//== starter
function workers(waiting, jobSeconds, maxWait, now, lowest, highest) {
  // your code here
  return now;
}
//== solution
function workers(waiting, jobSeconds, maxWait, now, lowest, highest) {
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
