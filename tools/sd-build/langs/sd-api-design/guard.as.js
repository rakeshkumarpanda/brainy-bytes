//== starter

function breaks(before, after) {
  // your code here
  return ["?"];
}
//== solution

function breaks(before, after) {
  const bad = new Set();                        // each name once
  for (const [field, needed] of Object.entries(after.request)) {
    if (needed && !before.request[field]) bad.add(field);
  }
  for (const [field, type] of Object.entries(before.answer)) {
    if (after.answer[field] !== type) bad.add(field);
  }
  return [...bad].sort();
}
//== tests
breaks({ request: { a: true }, answer: { x: "int" } }, { request: { a: true }, answer: { x: "int", y: "int" } })
breaks({ request: { a: true }, answer: { x: "int" } }, { request: { a: true, b: true, c: false }, answer: { x: "text" } })
breaks({ request: { a: false }, answer: { x: "int", z: "int" } }, { request: { a: true }, answer: { x: "int" } })
breaks({ request: { a: true }, answer: {} }, { request: {}, answer: {} })
breaks({ request: {}, answer: { n: "int" } }, { request: { n: true }, answer: {} })
