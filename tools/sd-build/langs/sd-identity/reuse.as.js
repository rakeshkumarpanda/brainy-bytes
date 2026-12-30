//== starter

function replay(events) {
  // your code here
  return ["?"];
}
//== solution

function replay(events) {
  const family = new Map();               // token -> the login it goes back to
  const used = new Set(), dead = new Set();
  const out = [];
  for (const event of events) {
    if (event[0] === "login") {
      family.set(event[1], event[1]);
      continue;
    }
    const [, old, fresh] = event;
    const first = family.get(old);
    if (first === undefined) {
      out.push("unknown");
    } else if (dead.has(first)) {
      out.push("dead");
    } else if (used.has(old)) {
      dead.add(first);
      out.push("reuse");
    } else {
      used.add(old);
      family.set(fresh, first);
      out.push("ok");
    }
  }
  return out;
}
//== tests
replay([["login", "a"], ["refresh", "a", "b"], ["refresh", "b", "c"]])
replay([["login", "a"], ["refresh", "a", "b"], ["refresh", "a", "x"], ["refresh", "b", "c"]])
replay([["login", "a"], ["login", "k"], ["refresh", "a", "b"], ["refresh", "a", "x"], ["refresh", "k", "l"], ["refresh", "x", "y"]])
replay([["refresh", "z", "q"]])
replay([])
