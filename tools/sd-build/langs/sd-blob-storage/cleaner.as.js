//== starter
function audit(rows, objects, now) {
  // your code here. Object.entries(rows) gives the keys with their rows
  return [["?"], ["?"]];
}
//== solution
function audit(rows, objects, now) {
  const remove = [];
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
