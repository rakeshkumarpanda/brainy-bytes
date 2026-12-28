//== starter
type Row = { state: "waiting" | "ready" | "deleted"; time: number };

function audit(rows: Record<string, Row>, objects: Record<string, number>, now: number): [remove: string[], report: string[]] {
  // your code here. Object.entries(rows) gives the keys with their rows
  return [["?"], ["?"]];
}
//== solution
type Row = { state: "waiting" | "ready" | "deleted"; time: number };

function audit(rows: Record<string, Row>, objects: Record<string, number>, now: number): [remove: string[], report: string[]] {
  const remove: string[] = [];
  for (const [key, written] of Object.entries(objects)) {
    if (key in rows) {
      if (rows[key].state === "deleted") remove.push(key);
    } else if (now - written > 24) {
      remove.push(key);
    }
  }
  const report = Object.keys(rows).filter((key) => rows[key].state === "ready" && !(key in objects));
  return [remove.sort(), report.sort()];
}
//== tests
audit({ a: { state: "ready", time: 0 }, b: { state: "ready", time: 0 } }, { a: 1 }, 50)
audit({}, { x: 10, y: 40 }, 50)
audit({ d: { state: "deleted", time: 45 } }, { d: 1 }, 50)
audit({ w: { state: "waiting", time: 49 } }, {}, 50)
