//== starter

function stream(events, size, slack) {
  // your code here
  return [[], 0];
}
//== solution

function stream(events, size, slack) {
  const newest = new Map(events.map(([source]) => [source, -Infinity]));   // nothing seen yet from any source
  const sums = new Map();
  const closed = [];
  let dropped = 0, mark = -Infinity;
  for (const [source, minute, amount] of events) {
    const start = minute - minute % size;
    if (start + size <= mark) dropped += amount;
    else sums.set(start, (sums.get(start) ?? 0) + amount);
    newest.set(source, Math.max(newest.get(source), minute));
    mark = Math.max(mark, Math.min(...newest.values()) - slack);
    for (const open of [...sums.keys()].sort((a, b) => a - b)) {
      if (open + size > mark) break;
      closed.push([open, sums.get(open)]);
      sums.delete(open);
    }
  }
  return [closed, dropped];
}
//== tests
stream([["A", 1, 5], ["A", 6, 1]], 5, 0)
stream([["A", 1, 5], ["A", 6, 1], ["A", 2, 7]], 5, 0)
stream([["A", 1, 5], ["A", 6, 1], ["A", 2, 7], ["A", 8, 1]], 5, 3)
stream([["A", 1, 1], ["A", 20, 1], ["B", 3, 1]], 5, 0)
stream([["A", 1, 1], ["B", 2, 2], ["A", 12, 3], ["B", 11, 4], ["B", 7, 9]], 5, 0)
stream([], 5, 0)
