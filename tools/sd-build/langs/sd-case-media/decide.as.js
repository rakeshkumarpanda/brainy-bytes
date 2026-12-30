//== starter
                 // path -> content

function decide(laptop, base, server) {
  // your code here. A path that is not there gives undefined
  return {};
}
//== solution
                 // path -> content

function decide(laptop, base, server) {
  const actions = {};
  for (const path of Object.keys({ ...laptop, ...base, ...server }).sort()) {
    const here = laptop[path], old = base[path], there = server[path];
    if (here === there) continue;
    if (there === old) {                              // only the laptop has changed it
      actions[path] = here !== undefined ? "up" : "delete on server";
    } else if (here === old) {                        // only the server has changed it
      actions[path] = there !== undefined ? "down" : "delete on laptop";
    } else if (here === undefined) {
      actions[path] = "down";
    } else if (there === undefined) {
      actions[path] = "up";
    } else {
      actions[path] = "conflict";
    }
  }
  return actions;
}
//== tests
decide({ a: "1" }, { a: "1" }, {})
decide({ a: "1" }, {}, {})
decide({ a: "2", b: "x" }, { a: "1", b: "x" }, { a: "3", b: "y" })
decide({}, { a: "1", c: "1" }, { a: "2", c: "1" })
