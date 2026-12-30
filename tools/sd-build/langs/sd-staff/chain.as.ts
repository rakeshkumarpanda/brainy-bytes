//== starter
type Work = Record<string, [weeks: number, needs: string[]]>;

function programme(work: Work): [end: number | null, critical: string[]] {
  // your code here
  return [-1, []];
}
//== solution
type Work = Record<string, [weeks: number, needs: string[]]>;

function programme(work: Work): [end: number | null, critical: string[]] {
  const end = new Map<string, number>();              // a Map keeps the order, so needs always stand before
  const open = new Set(Object.keys(work));
  while (open.size) {
    const ready = [...open].filter(n => work[n][1].every(x => end.has(x)));
    if (!ready.length) return [null, []];
    for (const n of ready) {
      const [weeks, needs] = work[n];
      end.set(n, Math.max(0, ...needs.map(x => end.get(x)!)) + weeks);
      open.delete(n);
    }
  }
  const last = Math.max(0, ...end.values());
  const latest = new Map([...end.keys()].map(n => [n, last]));
  for (const n of [...end.keys()].reverse()) {
    const [weeks, needs] = work[n];
    for (const x of needs) latest.set(x, Math.min(latest.get(x)!, latest.get(n)! - weeks));
  }
  return [last, [...end.keys()].filter(n => latest.get(n) === end.get(n)).sort()];
}
//== tests
programme({ a: [4, []], b: [6, ["a"]], c: [9, ["a"]], d: [5, ["b"]], e: [3, ["c", "d"]] })
programme({ end: [1, ["x", "y"]], x: [2, []], y: [2, []] })
programme({ a: [1, ["b"]], b: [1, ["a"]] })
programme({})
