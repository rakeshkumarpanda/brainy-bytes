//== starter
function relation(a, b) {
  // your code here
  return "equal";
}

function keep(versions) {
  // your code here
  return versions.map(([, value]) => value);
}
//== solution
function relation(a, b) {
  const names = Object.keys({ ...a, ...b });
  const less = names.every(n => (a[n] ?? 0) <= (b[n] ?? 0));
  const more = names.every(n => (a[n] ?? 0) >= (b[n] ?? 0));
  if (less && more) return "equal";
  return less ? "before" : more ? "after" : "concurrent";
}

function keep(versions) {
  const good = [];
  for (const [i, [clock, value]] of versions.entries()) {
    const older = versions.some(([other]) => relation(clock, other) === "before");
    const twin = versions.slice(0, i).some(([other]) => relation(clock, other) === "equal");
    if (!older && !twin) good.push(value);
  }
  return good;
}
//== tests
relation({ p: 1 }, { p: 2 })
relation({ p: 2 }, { p: 1, l: 1 })
relation({ p: 1, l: 0 }, { p: 1 })
keep([[{ p: 1 }, "milk"], [{ p: 2 }, "tea"], [{ p: 1, l: 1 }, "rice"]])
keep([[{ p: 2, l: 1 }, "all"], [{ p: 2 }, "tea"], [{ p: 1, l: 1 }, "rice"]])
keep([[{ p: 1 }, "a"], [{ p: 1 }, "b"]])
