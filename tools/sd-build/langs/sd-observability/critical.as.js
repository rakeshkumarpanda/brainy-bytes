//== starter

function selfTimes(spans) {
  // your code here
  return { nobody: 0 };
}
//== solution

function selfTimes(spans) {
  const own = {};
  for (const [id, , start, end] of spans) own[id] = end - start;
  for (const [, parent, start, end] of spans) {
    if (parent !== null) own[parent] -= end - start;
  }
  return own;
}
//== tests
selfTimes([["a", null, 0, 100]])
selfTimes([["a", null, 0, 100], ["b", "a", 20, 80]])
selfTimes([["g", null, 0, 260], ["o", "g", 20, 250], ["s", "o", 50, 90], ["p", "o", 90, 250]])
selfTimes([])
