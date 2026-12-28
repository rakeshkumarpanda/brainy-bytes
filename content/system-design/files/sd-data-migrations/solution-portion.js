// 7.4 Changing data while the system runs
// Assignment: One portion of a backfill. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-portion.js (Node.js 22 or newer).

function portion(rows, last, size) {
  const part = rows.filter(row => row.id > last).slice(0, size);
  if (part.length === 0) return [0, null];
  let filled = 0;
  for (const row of part) {
    if (row.full === null) {
      row.full = row.name;
      filled++;
    }
  }
  return [filled, part[part.length - 1].id];
}

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("portion([{ id: 1, name: \"a\", full: null }, { id: 4, name: \"b\", full: null }, { id: 9, name: \"c\", full: null }], 0, 2)", "[2,4]", () => portion([{ id: 1, name: "a", full: null }, { id: 4, name: "b", full: null }, { id: 9, name: "c", full: null }], 0, 2));
  await bbCheck("portion([{ id: 1, name: \"a\", full: \"A new\" }, { id: 4, name: \"b\", full: null }], 0, 2)", "[1,4]", () => portion([{ id: 1, name: "a", full: "A new" }, { id: 4, name: "b", full: null }], 0, 2));
  await bbCheck("portion([{ id: 1, name: \"a\", full: \"x\" }, { id: 4, name: \"b\", full: \"y\" }, { id: 9, name: \"c\", full: null }], 0, 2)", "[0,4]", () => portion([{ id: 1, name: "a", full: "x" }, { id: 4, name: "b", full: "y" }, { id: 9, name: "c", full: null }], 0, 2));
  await bbCheck("portion([{ id: 1, name: \"a\", full: null }], 1, 2)", "[0,null]", () => portion([{ id: 1, name: "a", full: null }], 1, 2));
  await bbCheck("((t) => [portion(t, 0, 5), t[0].full])([{ id: 3, name: \"old\", full: \"Asha\" }])", "[[0,3],\"Asha\"]", () => ((t) => [portion(t, 0, 5), t[0].full])([{ id: 3, name: "old", full: "Asha" }]));
}
bbMain();
